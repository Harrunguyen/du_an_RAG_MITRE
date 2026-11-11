import os
from pypdf import PdfReader

# Đường dẫn file PDF vừa tải và file TXT đầu ra
PDF_PATH = "NIST.SP.800-61r2.pdf"
OUTPUT_PATH = os.path.join("knowledge_base", "nist_800_61.txt")

def extract_nist_section3():
    if not os.path.exists(PDF_PATH):
        print(f"[!] Khong tim thay file {PDF_PATH}. Hay chac chắn ban da coppy file PDF vao cung thu muc script!")
        return

    reader = PdfReader(PDF_PATH)
    text_content = []

    # Trang 21 den trang 44 trong PDF tuong ung voi index 20 den 43 trong pypdf
    start_page = 20  # Trang 21
    end_page = 44    # Trang 44

    print(f"[*] Dang trich xuat text tu trang {start_page + 1} den trang {end_page}...")

    for page_num in range(start_page, end_page):
        page = reader.pages[page_num]
        text = page.extract_text()
        if text:
            text_content.append(text)

    # Ghi ra file TXT
    full_text = "\n\n".join(text_content)
    
    os.makedirs("knowledge_base", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(full_text)

    print(f"[+] Da trich xuat thanh cong! File luu tai: {OUTPUT_PATH}")

if __name__ == "__main__":
    extract_nist_section3()