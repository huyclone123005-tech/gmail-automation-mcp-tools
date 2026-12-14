FROM python:3.11-slim

WORKDIR /app
RUN useradd -m -u 1000 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY gmail_automation_mcp.py test_gmail_tools.py ./
USER appuser

CMD ["pytest", "test_gmail_tools.py", "-v"]
