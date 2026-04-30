import streamlit as st
import whisper
import google.generativeai as genai
from fpdf import FPDF
import os
import imageio_ffmpeg

# Add the bundled FFmpeg to the system PATH so Whisper can find it automatically
os.environ["PATH"] += os.pathsep + os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe())

# Gemini API Key
genai.configure(api_key="AIzaSyA04MgtS7Pm4SRLtQNthEB5K22aCOwHsrg")

st.set_page_config(page_title="AI Meeting Notes", layout="centered")

st.title("🎤 AI Meeting Notes Generator")
st.write("Upload your meeting audio and get transcript, summary & important points.")

# Input Options
input_method = st.radio("How would you like to provide the audio?", ["Upload File (Audio/Video)", "Record Microphone"])

uploaded_file = None
if input_method == "Upload File (Audio/Video)":
    uploaded_file = st.file_uploader("Upload Audio or Video File", type=["mp3", "wav", "m4a", "mp4", "mkv", "mov"])
else:
    uploaded_file = st.audio_input("Record a voice message or meeting")

if uploaded_file is not None:
    # Get extension correctly whether it's an uploaded file or a recorded stream
    ext = uploaded_file.name.split('.')[-1] if hasattr(uploaded_file, 'name') else 'wav'
    temp_filename = f"temp_input.{ext}"
    
    with open(temp_filename, "wb") as f:
        f.write(uploaded_file.read())

    st.success("Received successfully!")

    # Load Whisper
    with st.spinner("Transcribing (this supports both audio and video)..."):
        model = whisper.load_model("base")
        # task="translate" forces whisper to output the transcript in English, regardless of the spoken language!
        result = model.transcribe(temp_filename, task="translate")
        transcript = result["text"]

    st.subheader("📝 Transcript (Translated to English)")
    st.write(transcript)

    # GPT Processing
    with st.spinner("Generating summary & important points..."):
        prompt = f"""
        From the following meeting transcript, provide:

        1. Key Points (bullet)
        2. Action Items
        3. Decisions
        4. Short Summary

        CRITICAL INSTRUCTION: You MUST provide the entire response STRICTLY in English. Do not include any Tamil or other languages. Translate any non-English quotes to English.

        Transcript:
        {transcript}
        """

        model = genai.GenerativeModel("gemini-flash-latest")
        response = model.generate_content(prompt)
        output = response.text

    st.subheader("📌 Important Insights")
    st.write(output)

    # Generate Structured PDF
    import markdown
    from xhtml2pdf import pisa
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    
    # Convert Gemini's Markdown output into HTML
    # Add extensions to strictly enforce newlines and lists
    html_body = markdown.markdown(output, extensions=['nl2br', 'sane_lists', 'extra'])
    
    # Register Unicode Font directly into the PDF engine
    font_path = os.path.join(os.getcwd(), "NotoSansTamil-Regular.ttf")
    pdfmetrics.registerFont(TTFont('NotoSansTamil', font_path))
    
    html_content = f"""
    <html>
    <head>
    <style>
        body {{
            font-family: 'NotoSansTamil';
            font-size: 12px;
            line-height: 1.5;
        }}
        h1 {{ font-size: 18px; font-weight: bold; padding-bottom: 5px; }}
        h2 {{ font-size: 14px; font-weight: bold; margin-top: 15px; }}
        p {{ margin-bottom: 10px; }}
        ul {{ margin-bottom: 10px; margin-left: 20px; }}
        li {{ margin-bottom: 5px; }}
    </style>
    </head>
    <body>
    <h1>Meeting Summary</h1>
    {html_body}
    <br><br>
    <hr>
    <h2>FULL TRANSCRIPT:</h2>
    <p>{transcript}</p>
    </body>
    </html>
    """
    
    # Generate PDF safely with UTF-8
    with open("full_structured_summary.pdf", "w+b") as result_file:
        pisa.CreatePDF(html_content.encode("utf-8"), dest=result_file)
    
    with open("full_structured_summary.pdf", "rb") as f:
        st.download_button("📄 Download Structured PDF", f, file_name="full_structured_summary.pdf", mime="application/pdf")

    # Cleanup
    if os.path.exists(temp_filename):
        os.remove(temp_filename)