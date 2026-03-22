import docx2txt
import sys

def extract_docx(file_path, out_path):
    text = docx2txt.process(file_path)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(text)

extract_docx('openclaw_project_parts.docx', 'project_parts.txt')
extract_docx('openclaw_master_report.docx', 'master_report.txt')
extract_docx('openclaw_build_prompts.docx', 'build_prompts.txt')

try:
    import PyPDF2
    with open('openclaw_architecture.pdf', 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
    with open('architecture.txt', 'w', encoding='utf-8') as f:
        f.write(text)
except Exception as e:
    print(f"Error reading PDF: {e}")
