import streamlit as st

st.title("📝 Worksheet Factory")
st.write("ทดสอบระบบสำเร็จ ✅")

try:
    from weasyprint import HTML
    pdf_bytes = HTML(string="<h1>Hello PDF</h1>").write_pdf()
    st.success(f"WeasyPrint ทำงานได้! สร้าง PDF ขนาด {len(pdf_bytes)} bytes")
except Exception as e:
    st.error(f"WeasyPrint ยังมีปัญหา: {e}")
