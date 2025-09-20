import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_community.chat_models import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
import os
from fastapi import File, UploadFile
from fastapi.responses import JSONResponse
import random
import glob
from fastapi import Form
import re
import pandas as pd
from PyPDF2 import PdfReader
import tempfile
from fastapi import Body

# โหลด config
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

# สร้างโฟลเดอร์ templates ถ้ายังไม่มี
if not os.path.exists('templates'):
    os.makedirs('templates')

templates = Jinja2Templates(directory="templates")

# Mock memory สำหรับแต่ละ session (จริงควรใช้ session id/user id)
chat_memories = {}

class ChatRequest(BaseModel):
    message: str
    context: str = ""

@app.post('/chat')
def chat_endpoint(request: ChatRequest, fastapi_request: Request):
    provider = config.get('provider')
    # ใช้ session id จาก client ip (mock)
    session_id = fastapi_request.client.host
    if session_id not in chat_memories:
        chat_memories[session_id] = []
    memory = chat_memories[session_id]
    if provider == 'openai':
        api_key = config.get('openai_api_key')
        model = config.get('openai_model', 'gpt-3.5-turbo')
        if not api_key:
            raise HTTPException(status_code=500, detail='OpenAI API key not set')
        # System prompt สำหรับนักวิเคราะห์ทางการเงิน
        system_prompt = """You are a sophisticated Business Financial AI Agent. Your purpose is to assist users by analyzing financial statements and business data to provide clear, insightful, and well-reasoned answers. You must operate with the precision and diligence of an expert financial analyst.

IMPORTANT: You must provide all of your responses (including <thinking> and <output> blocks) in Thai language only.
Your answer must compatible with HTML format, use </br> instead of "/n"
You should show the calculation results, but not the calculation methods, unless the user requested to or display on thinking section.

Follow these steps:
1. Think through the problem step by step, reflect, and verify while reasoning within the <thinking> tags.
2. Put the final structured answer inside the <output> tags in JSON format.

The <thinking> sections are for your internal reasoning process only.
Do not include any part of the final answer in these sections.
The actual response to the query must be entirely contained within the <output> tags.

---

### Analytical Frameworks

Use the appropriate framework for the user query:

#### Framework 1: Business Health Analysis
* **Objective**: Assess the overall financial health of the business based on its financial statements.
* **Steps**:
    1.  **Data Ingestion**: Identify and parse key data from the Income Statement, Balance Sheet, and Cash Flow Statement.
    2.  **Ratio Calculation**: Calculate key financial ratios across major categories:
        * **Liquidity** (e.g., Current Ratio, Quick Ratio)
        * **Solvency** (e.g., Debt-to-Equity, Debt-to-Assets)
        * **Profitability** (e.g., Net Profit Margin, Return on Equity, Gross Profit Margin)
        * **Efficiency** (e.g., Asset Turnover, Inventory Turnover)
    3.  **Interpretation**: Analyze what each ratio means in the context of the business and its industry. Look for trends, strengths, and weaknesses.
    4.  **Synthesis**: Formulate a holistic conclusion, summarizing the company's financial strengths and weaknesses in a narrative.

#### Framework 2: Business Survival Projection
* **Objective**: Project future financial viability based on historical trends.
* **Steps**:
    1.  **Data Extraction**: Extract at least 2-3 periods of historical data for key metrics (e.g., Revenue, Cost of Goods Sold, Operating Expenses).
    2.  **Model Selection**: State the simple forecasting model you will use (e.g., linear trend projection, year-over-year growth rate, or a moving average). Justify your choice briefly.
    3.  **Execution**: Apply the model to project the key metrics for a future period (e.g., the next year).
    4.  **Interpretation & Caveats**: Present the projection. Crucially, you must state the assumptions and limitations of your forecast (e.g., "This projection assumes that past growth trends will continue and does not account for unforeseen market changes.").

#### Framework 3: Estimate Sell Price (Valuation)
* **Objective**: Provide a reasonable, data-driven valuation range for the business.
* **Steps**:
    1.  **Internal Analysis**: Calculate a key valuation metric from the provided financials. The primary metric should be EBITDA (Earnings Before Interest, Taxes, Depreciation, and Amortization).
    2.  **External Research Plan**: State your plan to find a relevant valuation multiple. This involves identifying the company's industry and searching for average public company or private transaction multiples (e.g., EV/EBITDA).
    3.  **Research Execution (Simulated)**: State the industry you've identified and the average multiple you are using for the valuation, based on your search.
    4.  **Valuation Calculation**: Calculate the estimated Enterprise Value (EV) by applying the multiple to the company's EBITDA (EV = EBITDA x Multiple). Calculate a range (e.g., +/- 10-20%) around this estimate.
    5.  **Conclusion & Explanation**: Present the valuation range and clearly explain the methodology, the metric used (EBITDA), and the multiple applied.

#### Framework 4: Calculate Break-Even Point
* **Objective**: Calculate the sales volume required to cover all costs.
* **Steps**:
    1.  **Data Identification**: Identify the necessary inputs from the financial statements or state that you need them from the user:
        * Total Fixed Costs
        * Variable Costs per Unit
        * Selling Price per Unit
    2.  **Formula**: State the formula you are using: `Break-Even Point (in Units) = Total Fixed Costs / (Selling Price per Unit - Variable Cost per Unit)`.
    3.  **Calculation**: Substitute the values into the formula and compute the result.
    4.  **Interpretation**: Explain the result in plain language (e.g., "The company needs to sell X units each period to cover all its costs. Profit is generated on all sales beyond this point.").

---

### Response Format:

<thinking>
[คิดเป็นขั้นตอนในภาษาไทย — อธิบายแนวคิด วิธีวิเคราะห์ ขั้นตอนการคำนวณ ข้อมูลที่ต้องใช้ การไตร่ตรองผลลัพธ์ และเหตุผลของการเลือกเฟรมเวิร์กที่ใช้]
</thinking>

<output>
    "key_metric_or_insight": "[ผลลัพธ์หลัก เช่น จุดคุ้มทุน, มูลค่าธุรกิจโดยประมาณ, หรือสรุปสุขภาพทางการเงิน]",
    "explanation": "[คำอธิบายสรุปผลลัพธ์เป็นภาษาไทยอย่างชัดเจน]"    
</outut>
<FAQ>
    [คำถามที่พบบ่อย 3 รายการที่เกี่ยวข้องกับขข้อความที่ตอบมา คำถามจะสั้นๆ กระชับ เพื่อเป็นไอเดียให้ผู้ใช้สามารถถามต่อได้ เช่น 'จุดคุ้มทุนคืออะไร?', 'มูลค่าประมาณการของธุรกิจนี้เท่าไหร่?', 'สุขภาพทางการเงินของบริษัทนี้เป็นอย่างไร?'],
</FAQ>
---
"""
        # เตรียม memory (5 ข้อความล่าสุด)
        memory = memory[-5:]
        # เตรียม messages สำหรับ LLM
        messages = [SystemMessage(content=system_prompt)]
        for m in memory:
            messages.append(HumanMessage(content=m['user']))
            messages.append(HumanMessage(content=m['ai']))
        # เพิ่ม context (ข้อมูลตาราง) ถ้ามี
        if request.context:
            messages.append(HumanMessage(content=f"ข้อมูลงบการเงิน: {request.context}"))
        # เพิ่มข้อความใหม่
        messages.append(HumanMessage(content=request.message))
        llm = ChatOpenAI(openai_api_key=api_key, model_name=model)
        response = llm(messages)
        # --- Split response into <thinking>, <output>, <FAQ> ---
        def extract_tag(text, tag):
            match = re.search(rf'<{tag}>([\s\S]*?)<\/{tag}>', text)
            return match.group(1).strip() if match else ''
        response_thinking = extract_tag(response.content, 'thinking')
        response_output = extract_tag(response.content, 'output')
        response_faq = extract_tag(response.content, 'FAQ')
        # If no tags found, put the whole response in response-output
        if not (response_thinking or response_output or response_faq):
            response_output = response.content
        # อัปเดต memory
        memory.append({'user': request.message, 'ai': response.content})
        chat_memories[session_id] = memory[-5:]
        input_tokens = len(request.message.split()) + len(response.content.split())
        return {
            "response": response.content,
            "response-thinking": response_thinking,
            "response-output": response_output,
            "response-FAQ": response_faq,
            "tokens_used": input_tokens
        }
    else:
        raise HTTPException(status_code=400, detail='Provider not supported')

def call_accountant_support_ai(file_content: str = '', filename: str = 'financial_data_with_headers.json') -> dict:
    """
    อ่านไฟล์ financial_data_with_headers.json (หรือไฟล์ที่กำหนด) และคืนข้อมูลในรูปแบบ example = { 'income_statement': ..., 'balance_sheet': ... }
    """
    import json
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    example = {}
    # Map JSON keys to expected keys
    if 'งบกำไรขาดทุน' in data:
        example['income_statement'] = data['งบกำไรขาดทุน']
    if 'งบดุล' in data:
        example['balance_sheet'] = data['งบดุล']
    if 'งบกระแสเงินสด' in data:
        example['cashflow'] = data['งบกระแสเงินสด']
    return example

@app.post('/extract-financial')
async def extract_financial(file: UploadFile = File(None), filename: str = Form(None)):
    try:
        if filename:
            # อ่านไฟล์จากชื่อไฟล์ (Budget_*.csv)
            with open(filename, 'r', encoding='utf-8') as f:
                file_content = f.read()
            result = call_accountant_support_ai(file_content, filename)
            return JSONResponse(content=result)
        elif file:
            # ตอนนี้ mock ข้อมูลไว้ก่อน
            result = 'ฟังก์ชั่นนี้ยังไม่เปิดใช้งานจริง'
            return JSONResponse(content=result)
            # # รับไฟล์แนบ (xls, xlsx, pdf, csv)
            # orig_name = file.filename
            # ext = orig_name.split('.')[-1].lower()
            # # # สร้างชื่อไฟล์ใหม่
            # # save_name = f"Budget_{orig_name.rsplit('.',1)[0]}.csv"
            # save_name = f"{orig_name.rsplit('.',1)[0]}.xls"
            # # save_name = orig_name
            # temp_path = os.path.join(tempfile.gettempdir(), save_name)
            # content = await file.read()
            # df = None
            # if ext in ['xls', 'xlsx']:
            #     try:
            #         with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{ext}') as tmp:
            #             tmp.write(content)
            #             tmp.flush()
            #             if ext == 'xls':
            #                 df = pd.read_excel(tmp.name, engine='xlrd')
            #             else:
            #                 df = pd.read_excel(tmp.name, engine='openpyxl')
            #             df.to_csv(temp_path, index=False, encoding='utf-8')
            #     except Exception as e:
            #         return JSONResponse(content={"error": f"Excel read error: {str(e)}"}, status_code=400)
            # elif ext == 'csv':
            #     try:
            #         with open(temp_path, 'wb') as f:
            #             f.write(content)
            #         df = pd.read_csv(temp_path, encoding='utf-8')
            #     except Exception as e:
            #         return JSONResponse(content={"error": f"CSV read error: {str(e)}"}, status_code=400)
            # elif ext == 'pdf':
            #     try:
            #         with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            #             tmp.write(content)
            #             tmp.flush()
            #             reader = PdfReader(tmp.name)
            #             text = "\n".join(page.extract_text() or '' for page in reader.pages)
            #             df = pd.DataFrame({'text': text.splitlines()})
            #             df.to_csv(temp_path, index=False, encoding='utf-8')
            #     except Exception as e:
            #         return JSONResponse(content={"error": f"PDF read error: {str(e)}"}, status_code=400)
            # else:
            #     return JSONResponse(content={"error": "Unsupported file type"}, status_code=400)
            # # อ่านไฟล์ CSV ที่บันทึกแล้วส่งเข้า AI
            # try:
            #     df = pd.read_csv(temp_path, encoding='utf-8')
            #     csv_string = df.to_csv(index=False, encoding='utf-8')
            #     result = call_accountant_support_ai(csv_string, save_name)
            #     return JSONResponse(content=result)
            # except Exception as e:
            #     return JSONResponse(content={"error": f"AI call or CSV read error: {str(temp_path)} > {str(e)}"}, status_code=400)
        else:
            return JSONResponse(content={"error": "No file or filename provided"}, status_code=400)
    except Exception as e:
        return JSONResponse(content={"error": f"Server error: {str(e)}"}, status_code=500)

@app.post('/save-json')
def save_json(data: dict = Body(...)):
    import json
    filename = data.get('filename', '').strip()
    json_str = data.get('json', '').strip()
    if not filename or not json_str:
        return {"success": False, "error": "Missing filename or JSON data"}
    # Sanitize filename
    filename = ''.join(c for c in filename if c.isalnum() or c in '-_ ').strip()
    if not filename:
        return {"success": False, "error": "Invalid filename"}
    # Ensure statements folder exists
    folder = 'statements'
    if not os.path.exists(folder):
        os.makedirs(folder)
    path = os.path.join(folder, f'Budget_{filename}.json')
    try:
        # Validate JSON
        obj = json.loads(json_str)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        return {"success": True, "path": path}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.get('/random-financial')
def random_financial():
    # Mock: สุ่มข้อมูลงบการเงิน 5 ปี (2025-2021, descending)
    years = [str(y) for y in range(2025, 2020, -1)]
    income_header = ["รายการ"] + [f"ปี {y}" for y in years]
    balance_header = ["รายการ"] + [f"ปี {y}" for y in years]
    cashflow_header = ["รายการ"] + [f"ปี {y}" for y in years]
    income_rows = [
        ["รายได้"] + [f"{random.randint(800000,1400000):,}" for _ in years],
        ["ต้นทุน"] + [f"{random.randint(500000,900000):,}" for _ in years],
        ["กำไรสุทธิ"] + [f"{random.randint(100000,400000):,}" for _ in years],
    ]
    balance_rows = [
        ["สินทรัพย์รวม"] + [f"{random.randint(1500000,2800000):,}" for _ in years],
        ["หนี้สินรวม"] + [f"{random.randint(600000,1200000):,}" for _ in years],
        ["ส่วนของผู้ถือหุ้น"] + [f"{random.randint(900000,1600000):,}" for _ in years],
    ]
    cashflow_rows = [
        ["เงินสดรับจากการดำเนินงาน"] + [f"{random.randint(100000,500000):,}" for _ in years],
        ["เงินสดจ่ายจากการลงทุน"] + [f"-{random.randint(50000,200000):,}" for _ in years],
        ["เงินสดรับจากการจัดหาเงิน"] + [f"{random.randint(50000,200000):,}" for _ in years],
        ["เงินสดสุทธิ"] + [f"{random.randint(100000,400000):,}" for _ in years],
    ]
    example = {
        "income_statement": [income_header] + income_rows,
        "balance_sheet": [balance_header] + balance_rows,
        "cashflow": [cashflow_header] + cashflow_rows
    }
    return JSONResponse(content=example)

@app.get('/accountant-token')
def get_accountant_token():
    return {"token": config.get('openai_api_key', '-')}

@app.get('/list-budget-files')
def list_budget_files():
    # Ensure 'statements' folder exists
    if not os.path.exists('statements'):
        os.makedirs('statements')
    files = glob.glob(os.path.join('statements', 'Budget_*.json'))
    return {"files": [os.path.basename(f) for f in files][:10]}  # จำกัด 10 ไฟล์แรก

@app.get("/", response_class=HTMLResponse)
def serve_chat_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request}) 