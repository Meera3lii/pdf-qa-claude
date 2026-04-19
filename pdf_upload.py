import streamlit as st
import anthropic
import fitz
import base64
import tempfile
import os

st.set_page_config(page_title="PDF Q&A", layout="wide")
st.title("PDF Q&A")
st.caption("Upload any PDF, ask a question, and Claude answers from the document.")

with st.sidebar:
    st.header("Settings")
    use_vision = st.toggle("Read figures & diagrams (Vision)", value=True)
    st.markdown("---")
    st.markdown("**How it works:**")
    st.markdown("1. Upload a PDF\n2. Ask a question\n3. Claude reads the document and answers")


uploaded_file = st.file_uploader("Upload your PDF", type="pdf")

if uploaded_file is not None:

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    st.success(f"Loaded: **{uploaded_file.name}**")


    @st.cache_data(show_spinner="Reading PDF...")
    def extract_pdf(path, vision):
        doc = fitz.open(path)
        pages_text = []
        pages_images = []

        for page in doc:
            pages_text.append(page.get_text())
            if vision:
                pix = page.get_pixmap(dpi=150)
                img_bytes = pix.tobytes("png")
                pages_images.append(base64.standard_b64encode(img_bytes).decode("utf-8"))

        doc.close()
        return pages_text, pages_images

    pages_text, pages_images = extract_pdf(tmp_path, use_vision)
    full_text = "\n\n".join(pages_text)


    st.info(f" {len(pages_text)} page(s) detected")


    st.markdown("---")
    question = st.text_input(" Ask a question about the document")

    if st.button("Get Answer", type="primary"):
        if not question.strip():
            st.warning("Please enter a question first.")
        else:
            with st.spinner("Claude is reading the document..."):
                client = anthropic.Anthropic(api_key="your-api-key")


                content = []

                if use_vision and pages_images:
                    for i, img_b64 in enumerate(pages_images):
                        content.append({
                            "type": "text",
                            "text": f"--- Page {i+1} ---"
                        })
                        content.append({
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": img_b64
                            }
                        })
                else:
                    content.append({
                        "type": "text",
                        "text": f"Here is the document text:\n\n{full_text}"
                    })

                content.append({
                    "type": "text",
                    "text": (
                        f"Based ONLY on the document above, answer this question:\n\n"
                        f"**{question}**\n\n"
                        "If the answer is not in the document, say so clearly. "
                        "Do not use outside knowledge."
                    )
                })

                response = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1024,
                    messages=[{"role": "user", "content": content}]
                )

                answer = response.content[0].text

            st.markdown("### Answer")
            st.success(answer)


    os.unlink(tmp_path)

else:
    st.info("Upload a PDF to get started.")