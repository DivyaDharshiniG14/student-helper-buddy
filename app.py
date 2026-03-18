import streamlit as st
import google.generativeai as genai
import PyPDF2 as pdf
import os

st.set_page_config(
    page_title="Student Helper Buddy",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

def extract_text_from_pdf(uploaded_file):
    try:
        pdf_reader = pdf.PdfReader(uploaded_file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        st.error(f"Error reading PDF file: {e}")
        return None

def get_gemini_response(prompt):
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred: {e}"


def create_prompt(mode, **kwargs):
    prompts = {
        "PDF Q&A": (
            "You are an expert Q&A bot. I will provide you with text extracted from a PDF and a question. "
            "Your task is to find the answer to the question within the provided text. "
            "Provide a concise, student-friendly, and accurate answer. If the answer is not in the text, "
            "clearly state that.\n\n"
            "--- TEXT FROM PDF ---\n{text}\n\n"
            "--- QUESTION ---\n{question}\n\n"
            "--- ANSWER ---\n"
        ),
        "Summarize PDF": (
            "You are an expert summarizer. I will provide you with text extracted from a PDF. "
            "Your task is to summarize the content into 5-7 key bullet points. "
            "The summary should be clear, concise, and easy for a student to study from.\n\n"
            "--- TEXT TO SUMMARIZE ---\n{text}\n\n"
            "--- SUMMARY (5-7 bullet points) ---\n"
        ),
        "Explain Code": (
            "You are an expert code explainer. I will provide you with a code snippet. "
            "Your task is to explain it step-by-step in a beginner-friendly language. "
            "Use simple analogies or examples where possible to make the concepts easy to understand.\n\n"
            "--- CODE SNIPPET ---\n```\n{code}\n```\n\n"
            "--- STEP-BY-STEP EXPLANATION ---\n"
        ),
        "Interview Practice": (
            "You are an expert career coach. I will provide you with a job role. "
            "Your task is to generate 5 relevant interview questions for this role. "
            "For each question, also provide an optional 'Pro Tip' on what the interviewer is looking for in a good answer. "
            "The questions should be realistic and specific to the role.\n\n"
            "--- JOB ROLE ---\n{role}\n\n"
            "--- 5 INTERVIEW QUESTIONS WITH TIPS ---\n"
        )
    }
    return prompts[mode].format(**kwargs)

# Streamlit UI
with st.sidebar:
    st.title("🛠️ Configuration")
    st.markdown("Enter your Google Gemini API Key below.")
    api_key = st.text_input("Gemini API Key", type="password", label_visibility="collapsed", placeholder="Enter your Gemini API Key")

    if api_key:
        try:
            genai.configure(api_key=api_key)
            st.success("API Key configured successfully! ✅")
        except Exception as e:
            st.error(f"Invalid API Key or configuration error: {e}")

    st.markdown("---")
    st.header("⚙️ Select a Mode")
    mode = st.radio(
        "Choose the tool you want to use:",
        ("❓ PDF Q&A", "📄 Summarize PDF", "💻 Explain Code", "👔 Interview Practice"),
        label_visibility="collapsed"
    )

st.title("🎓 Student Helper Buddy")
st.markdown("Your one-stop AI assistant for studying, coding, and interview prep!")

#Feature Implementations
if mode == "❓ PDF Q&A":
    st.header("💬 Ask Questions About Your PDF")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    uploaded_file = st.file_uploader("Upload your PDF document", type="pdf")

    if uploaded_file:
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        user_question = st.chat_input("What is your question about the PDF?")

        if user_question:
            st.session_state.chat_history.append({"role": "user", "content": user_question})
            with st.chat_message("user"):
                st.markdown(user_question)

            with st.spinner("Analyzing PDF and finding the answer..."):
                if not api_key:
                    st.error("Please enter your Gemini API Key in the sidebar.")
                else:
                    raw_text = extract_text_from_pdf(uploaded_file)
                    if raw_text:
                        context = "Previous conversation:\n"
                        for chat in st.session_state.chat_history[-5:]:
                            context += f"{chat['role']}: {chat['content']}\n"

                        full_prompt_text = create_prompt(
                            mode="PDF Q&A",
                            text=raw_text,
                            question=f"{context}\nNew Question: {user_question}"
                        )
                        response = get_gemini_response(full_prompt_text)
                        st.session_state.chat_history.append({"role": "assistant", "content": response})
                        with st.chat_message("assistant"):
                            st.markdown(response)
                    else:
                        st.error("Could not extract text from the PDF.")

elif mode == "📄 Summarize PDF":
    st.header("📝 Get a Quick Summary of Your PDF")
    uploaded_file = st.file_uploader("Upload your PDF document", type="pdf")

    if st.button("Generate Summary"):
        if not api_key:
            st.error("Please enter your Gemini API Key in the sidebar.")
        elif uploaded_file:
            with st.spinner("Extracting text and summarizing..."):
                raw_text = extract_text_from_pdf(uploaded_file)
                if raw_text:
                    prompt = create_prompt(mode="Summarize PDF", text=raw_text)
                    summary = get_gemini_response(prompt)
                    st.subheader("Summary:")
                    st.markdown(summary)
                else:
                    st.error("Could not extract text from the PDF.")
        else:
            st.warning("Please upload a PDF file first.")

elif mode == "💻 Explain Code":
    st.header("🧑‍💻 Understand Code Snippets")
    code_snippet = st.text_area("Paste your code here:", height=200, placeholder="e.g., def hello_world():\n    print('Hello, World!')")

    if st.button("Explain Code"):
        if not api_key:
            st.error("Please enter your Gemini API Key in the sidebar.")
        elif code_snippet:
            with st.spinner("Thinking..."):
                prompt = create_prompt(mode="Explain Code", code=code_snippet)
                explanation = get_gemini_response(prompt)
                st.subheader("Explanation:")
                st.markdown(explanation, unsafe_allow_html=True)
        else:
            st.warning("Please paste a code snippet to explain.")

elif mode == "👔 Interview Practice":
    st.header("💼 Prepare for Your Next Interview")
    job_role = st.text_input("Enter the job role you are applying for:", placeholder="e.g., Software Engineer Intern, Data Analyst")

    if st.button("Generate Questions"):
        if not api_key:
            st.error("Please enter your Gemini API Key in the sidebar.")
        elif job_role:
            with st.spinner("Generating role-specific questions..."):
                prompt = create_prompt(mode="Interview Practice", role=job_role)
                questions = get_gemini_response(prompt)
                st.subheader(f"Interview Questions for a {job_role}:")
                st.markdown(questions)
        else:
            st.warning("Please enter a job role.")
