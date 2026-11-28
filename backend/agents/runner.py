import asyncio
import json
import logging
import os
import platform
import smtplib
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pdfkit  # type: ignore
from agents import (
    Agent,
    AsyncOpenAI,
    OpenAIChatCompletionsModel,
    Runner,
    enable_verbose_stdout_logging,
    function_tool,
)
from agents.run import RunConfig
from dotenv import load_dotenv

from backend.utils.formatters import format_google_sheet_row
from backend.utils.validation import validate_invoice_data
from .prompts.delivery_prompt import INVOICE_DELIVERY_PROMPT  # type: ignore
from .prompts.template_prompt import INVOICE_TEMPLATE_PROMPT  # type: ignore
from .prompts.validation_prompt import INVOICE_VALIDATION_PROMPT  # type: ignore

logger = logging.getLogger(__name__)

load_dotenv()

# Set AGENTS_VERBOSE=true to print every agent step (useful while debugging).
if os.getenv("AGENTS_VERBOSE", "false").lower() == "true":
    enable_verbose_stdout_logging()

openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY is not set in the environment variable")

external_client = AsyncOpenAI(api_key=openai_api_key)

model = OpenAIChatCompletionsModel(model="gpt-4o-mini", openai_client=external_client)

config = RunConfig(
    model=model,
    model_provider=external_client,  # type: ignore
    tracing_disabled=False,
)


@function_tool
def send_email_tool(email_to: str, pdf_path: str) -> str:
    """Send invoice PDF to client email with static message."""
    logger.info("send_email_tool: sending invoice to %s", email_to)
    try:
        msg = MIMEMultipart()
        msg['From'] = os.getenv("GMAIL_EMAIL", "")
        msg['To'] = email_to
        msg['Subject'] = "AutoInvoice AI – Invoice Attached ✅"
        body = "Your invoice is attached. Please pay by due date."
        msg.attach(MIMEText(body, 'plain'))

        with open(pdf_path, "rb") as f:
            part = MIMEApplication(f.read(), Name="invoice.pdf")
            part['Content-Disposition'] = 'attachment; filename="invoice.pdf"'
            msg.attach(part)

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            app_password = os.getenv("GMAIL_APP_PASSWORD")
            if not app_password:
                raise ValueError("GMAIL_APP_PASSWORD is missing from the environment")

            server.login(os.getenv("GMAIL_EMAIL", ""), app_password)
            server.send_message(msg)
        logger.info("Email sent to %s", email_to)
        return json.dumps({"status": "success", "message": "Email sent"})
    except Exception as e:
        logger.exception("Email send failed")
        return json.dumps({"error": "Failed to send email", "details": str(e)})


def get_wkhtmltopdf_path() -> str:
    """Get wkhtmltopdf path based on OS."""
    env_path = os.getenv("WKHTMLTOPDF_PATH")
    if env_path:
        return env_path
    
    # Auto-detect based on OS
    system = platform.system()
    if system == "Windows":
        return r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    elif system == "Darwin":  # macOS
        return "/usr/local/bin/wkhtmltopdf"
    else:  # Linux
        return "/usr/bin/wkhtmltopdf"

@function_tool
def generate_pdf_tool(html_content: str, data_json: str) -> str:
    logger.info("generate_pdf_tool: rendering %d characters of HTML", len(html_content))

    try:
        data = json.loads(data_json)
        client_info = data.get("client_information", {})
        client_name = client_info.get("client_name", "Unknown_Client").replace(" ", "_")
        pdf_filename = f"{client_name}_{datetime.now().strftime('%Y%m%d')}.pdf"
        pdf_path = f"invoices/{pdf_filename}"
        os.makedirs("invoices", exist_ok=True)

        wkhtmltopdf_path = get_wkhtmltopdf_path()
        logger.debug("Using wkhtmltopdf at %s", wkhtmltopdf_path)
        config = pdfkit.configuration(wkhtmltopdf=wkhtmltopdf_path)

        options = {
            'page-size': 'A4',
            'margin-top': '0.75in',
            'margin-right': '0.75in',
            'margin-bottom': '0.75in',
            'margin-left': '0.75in',
            'encoding': 'UTF-8',
            'no-outline': None,
            'enable-local-file-access': None,
            'quiet': ''
        }

        logger.info("Generating PDF: %s", pdf_path)
        pdfkit.from_string(html_content, pdf_path, configuration=config, options=options)

        return json.dumps({
            "status": "success",
            "pdf_path": pdf_path,
            "filename": pdf_filename
        })

    except Exception as e:
        logger.exception("PDF generation failed")
        return json.dumps({
            "status": "error",
            "error": str(e)
        })


invoice_delivery_agent = Agent(
    name="Invoice Delivery Agent",
    instructions=INVOICE_DELIVERY_PROMPT,
    tools=[generate_pdf_tool, send_email_tool],
    # output_type=DeliveryOutput,
)


from jinja2 import Environment, FileSystemLoader

@function_tool
def render_invoice_template(data_json: str, design_id: int = 1) -> str:
    """Render invoice HTML based on design_id."""
    logger.info("render_invoice_template: design %s", design_id)

    # Parse JSON
    try:
        data = json.loads(data_json)
    except Exception as e:
        logger.warning("Invalid JSON in data_json: %s", e)
        return json.dumps({"error": "Invalid JSON in data_json"})

    # Map design_id to template
    design_map = {1: "invoice.html"}
    template_name = design_map.get(design_id, "invoice.html")

    # Load template from 'templates/' folder
    try:
        env = Environment(loader=FileSystemLoader('templates'))
        template = env.get_template(template_name)
    except Exception as e:
        logger.error("Template load failed: %s", e)
        return json.dumps({"error": f"Template '{template_name}' not found in 'templates/' folder"})

    # Render HTML
    try:
        html_content = template.render(**data)
        return json.dumps(
            {
              "html_content": html_content
            }
            )
    except Exception as e:
        logger.exception("Template rendering failed")
        return json.dumps(
            {
              "error": "Template rendering failed", "details": str(e)
            }
            )


invoice_template_agent = Agent(
    name="Invoice Template Agent",
    instructions=INVOICE_TEMPLATE_PROMPT,
    tools=[render_invoice_template], 
    handoffs=[invoice_delivery_agent],
)


invoice_validation_agent = Agent(
    name="Invoice Validation Agent",
    instructions=INVOICE_VALIDATION_PROMPT,
    handoffs=[invoice_template_agent],
)


async def process_client(client_data):
    formatted_data = format_google_sheet_row(client_data)

    data_json = json.dumps(formatted_data)

    validate_data = validate_invoice_data(data_json)

    prompt = f"Process this invoice data: {validate_data}"
    result = await Runner.run(invoice_validation_agent, prompt, run_config=config)

    logger.info("Client processed: %s", formatted_data["client_information"]["client_name"])
    return result.final_output


async def process_all_clients(all_client_data):
    logger.info("Processing %d clients", len(all_client_data))

    results = []
    for client in all_client_data:
        try:
            res = await process_client(client)
        except ValueError as e:
            # Bad row: report it and move on, without calling the model.
            name = str(client.get("client_name", "Unknown")).strip() or "Unknown"
            logger.warning("Skipped %s: %s", name, e)
            res = json.dumps({"client_name": name, "status": f"Skipped: {e}", "pdf_path": None})
        results.append(res)
        await asyncio.sleep(2)

    return results
