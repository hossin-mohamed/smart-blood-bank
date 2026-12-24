import os
import pandas as pd

ai_report_path = "synthetic_blood_bank/output/ai_report.csv"
if not os.path.exists(ai_report_path):
    print("AI report not found.")
    exit(1)

df = pd.read_csv(ai_report_path)

total_hospitals = df['hospital_id'].nunique()
total_blood_types = df['blood_type'].nunique()
total_predicted_demand = df['predicted_demand'].sum()

risk_counts = df['shortage_risk'].value_counts().to_dict()

html_content = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>تقرير نظام بنك الدم الذكي (Smart Blood Bank AI)</title>
    <style>
        body {{ font-family: 'Segoe AI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f7f6; margin: 0; padding: 20px; color: #333; }}
        .container {{ max-width: 1200px; margin: auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
        h1 {{ color: #c0392b; text-align: center; margin-bottom: 10px; }}
        .subtitle {{ text-align: center; color: #7f8c8d; margin-bottom: 30px; font-size: 1.1em; }}
        .cards {{ display: flex; justify-content: space-around; margin-bottom: 30px; gap: 15px; flex-wrap: wrap; }}
        .card {{ background: #fff; border-top: 5px solid #e74c3c; border-radius: 8px; padding: 20px; flex: 1; min-width: 220px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); text-align: center; }}
        .card h3 {{ margin: 0; color: #2c3e50; font-size: 1.1em; }}
        .card p {{ font-size: 1.8em; font-weight: bold; color: #e74c3c; margin: 10px 0 0; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; background: white; }}
        th, td {{ padding: 12px 15px; text-align: center; border-bottom: 1px solid #ddd; }}
        th {{ background-color: #e74c3c; color: white; font-weight: bold; }}
        tr:hover {{ background-color: #f1f1f1; }}
        .badge {{ padding: 6px 12px; border-radius: 20px; font-weight: bold; color: white; display: inline-block; }}
        .High {{ background-color: #e74c3c; }}
        .Medium {{ background-color: #f39c12; }}
        .Low {{ background-color: #27ae60; }}
        .footer {{ text-align: center; margin-top: 40px; color: #95a5a6; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🩸 لوحة تحكم نظام بنك الدم الذكي (Smart Blood Bank AI)</h1>
        <div class="subtitle">تقرير تقييم المخاطر وتنبؤ الطلب لـ 7 أيام القادمة (مُدار بالذكاء الاصطناعي)</div>
        
        <div class="cards">
            <div class="card">
                <h3>إجمالي المنشآت الطبية</h3>
                <p>{total_hospitals}</p>
            </div>
            <div class="card">
                <h3>فصائل الدم المُدارة</h3>
                <p>{total_blood_types}</p>
            </div>
            <div class="card">
                <h3>إجمالي الطلب المتوقع (7 أيام)</h3>
                <p>{total_predicted_demand:,.0f} وحدة</p>
            </div>
            <div class="card" style="border-top-color: #e67e22;">
                <h3>حالات الخطر (High Risk)</h3>
                <p style="color: #e67e22;">{risk_counts.get('High', 0)}</p>
            </div>
        </div>

        <h2>📋 عينة من تقرير الذكاء الاصطناعي (AI_REPORT)</h2>
        <table>
            <thead>
                <tr>
                    <th>معرّف المنشأة (Hospital ID)</th>
                    <th>فصيلة الدم (Blood Type)</th>
                    <th>الطلب المتوقع (Predicted Demand)</th>
                    <th>الرصيد المتوقع (Expected Stock)</th>
                    <th>مستوى خطر النقص (Shortage Risk)</th>
                </tr>
            </thead>
            <tbody>
"""

for _, row in df.head(25).iterrows():
    risk = row['shortage_risk']
    html_content += f"""
                <tr>
                    <td>{row['hospital_id']}</td>
                    <td><b>{row['blood_type']}</b></td>
                    <td>{row['predicted_demand']:.1f}</td>
                    <td>{row['expected_stock']:.1f}</td>
                    <td><span class="badge {risk}">{risk}</span></td>
                </tr>
    """

html_content += f"""
            </tbody>
        </table>
        <div class="footer">
            تم توليد هذا التقرير تلقائياً بواسطة نظام التنبؤ الذكي لبنك الدم • تم اعتماد Seed 42 لضمان التوافقية والثبات.
        </div>
    </div>
</body>
</html>
"""

output_html = "synthetic_blood_bank/output/dashboard.html"
with open(output_html, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML Dashboard successfully generated at: {output_html}")
