import pandas as pd
import os
from dotenv import load_dotenv
load_dotenv()  # 加载 .env 文件中的环境变量
from openai import OpenAI

# ================= 配置区域（你只需要改这一个地方） =================
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
# =================================================================

EXCEL_FILE = "sales_data.xlsx"

def calculate_metrics(df):
    total_sales = df["sales_amount"].sum()
    total_orders = df["orders"].sum()
    avg_daily_sales = df.groupby("date")["sales_amount"].sum().mean()
    
    category_sales = df.groupby("category")["sales_amount"].sum()
    top_category = category_sales.idxmax()
    top_value = category_sales.max()
    
    daily_sales = df.groupby("date")["sales_amount"].sum().reset_index()
    max_day = daily_sales.loc[daily_sales["sales_amount"].idxmax()]
    min_day = daily_sales.loc[daily_sales["sales_amount"].idxmin()]
    
    # 简单环比（前2天 vs 后2天）
    if len(daily_sales) >= 4:
        recent = daily_sales.iloc[-2:]["sales_amount"].sum()
        previous = daily_sales.iloc[:2]["sales_amount"].sum()
        change_pct = (recent - previous) / previous * 100 if previous != 0 else 0
    else:
        change_pct = 0
    
    metrics_text = f"""
【总销售额】: {total_sales:.0f} 元
【总订单数】: {total_orders} 单
【日均销售额】: {avg_daily_sales:.0f} 元
【销售额最高的品类】: {top_category} ({top_value:.0f} 元)
【销售额最高的日期】: {max_day['date']} ({max_day['sales_amount']:.0f} 元)
【销售额最低的日期】: {min_day['date']} ({min_day['sales_amount']:.0f} 元)
【环比上周变化】: {change_pct:+.1f}%
"""
    return metrics_text

def generate_prompt(metrics_text):
    prompt = f"""你是一个专业的商业分析师。根据以下销售数据指标，写一份简短的中文周报。
要求：
1. 结构为：核心结论、亮点、风险提示、一条可执行建议。
2. 语气专业、简洁，不超过250字。
3. 用Markdown格式，标题为“## 销售周报”。

数据指标：
{metrics_text}

请直接输出周报内容，不要加额外解释。"""
    return prompt

def call_llm(prompt):
    client = OpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=GROQ_API_KEY
    )
    response = client.chat.completions.create(
       model="llama-3.1-8b-instant",   # 最新的免费模型
        messages=[
            {"role": "system", "content": "你是一名资深商业分析师，擅长用数据说话。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        max_tokens=500
    )
    return response.choices[0].message.content

def main():
    if not os.path.exists(EXCEL_FILE):
        print(f"错误：找不到 {EXCEL_FILE}，请确保文件和脚本在同一目录。")
        return
    df = pd.read_excel(EXCEL_FILE)
    print("✓ 数据读取成功")
    
    metrics = calculate_metrics(df)
    print("✓ 指标计算完成")
    print("\n【计算出的指标预览】")
    print(metrics)
    
    prompt = generate_prompt(metrics)
    print("\n⏳ 正在调用AI生成周报（可能需要几秒钟）...")
    try:
        report = call_llm(prompt)
        print("\n【生成的周报】")
        print(report)
        with open("weekly_report.md", "w", encoding="utf-8") as f:
            f.write(report)
        print("\n✓ 周报已保存为 weekly_report.md")
    except Exception as e:
        print(f"调用AI失败：{e}")
        print("请检查API Key是否正确，以及网络是否通畅。")

if __name__ == "__main__":
    main()