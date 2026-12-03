================================================================================
TRO LY AI PHAN TICH NHAT KY VA ANH XA MITRE ATT&CK
Huong dan cai dat, chay cac phep do va chay demo
================================================================================

Du an cong nghe thong tin - Khoa Cong nghe thong tin
Truong Dai hoc Ton Duc Thang

Nguyen Thanh Phu   - 52300238
Dang Lam Anh Vu    - 52300270
Giang vien huong dan: PGS.TS Truong Dinh Tu

Ma nguon: https://github.com/Harrunguyen/du_an_RAG_MITRE

Tep nay viet khong dau de doc duoc tren moi may. Ban co day du bang tieng Viet
co dau nam o README.md, va nhat ky thuc nghiem nam o docs/README.md.


================================================================================
1. YEU CAU HE THONG
================================================================================

  - Python 3.10 tro len   (da kiem tren 3.10.12)
  - Ollama                (de chay mo hinh ngon ngu cuc bo)
  - Khoang 4 GB dia trong cho du lieu va kho tri thuc
  - RAM toi thieu 8 GB. He thong da chay tron ven tren may 15,25 GB RAM,
    hoan toan bang CPU, khong can GPU.

Luu y ve toc do: khong co GPU thi mot cua so mat khoang 23 giay voi cau hinh A
va khoang 68 giay voi cau hinh B20. Day la ket qua do that, khong phai uoc tinh.


================================================================================
2. CAI DAT
================================================================================

2.1. Thu vien Python

Du an co chu dich dung rat it phu thuoc. Chi can hai goi:

    pip install pyyaml python-evtx

  - pyyaml       doc cac tep cau hinh trong configs/
  - python-evtx  doc nhat ky su kien Windows dinh dang .evtx

Hai goi tuy chon, khong can cho duong chay chinh:

    pip install pytest                 # chay bo kiem thu bang pytest
    pip install sentence-transformers  # chi can neu muon chay lai phep thu
                                       # xep hang lai bang Cross-encoder,
                                       # von da do va bi loai bo

Khau truy xuat BM25 duoc tu cai dat trong src/retrieve/bm25.py nen khong can
thu vien tim kiem nao. Khau tai du lieu dung urllib cua thu vien chuan nen
khong can requests.

2.2. Ollama va mo hinh ngon ngu

Tai Ollama tai https://ollama.com roi chay:

    ollama serve
    ollama pull qwen2.5:7b

Mac dinh he thong goi Ollama o http://localhost:11434. Neu may ban dung cong
khac thi sua trong src/generate/llm.py.

Kiem tra Ollama da san sang:

    python -m src.generate.llm

Lenh nay goi thu mot luot va in ra mo hinh dang nam tren GPU hay CPU.


================================================================================
3. CHUAN BI DU LIEU
================================================================================

Thu muc data/ KHONG nam trong kho ma nguon vi dung luong lon va vi day la du
lieu dan xuat. Dung lai bang hai lenh duoi day.

3.1. Kho tri thuc ATT&CK

    python -m src.kb.fetch_attack    # tai ban STIX da ghim, doi chieu sha256
    python -m src.kb.build           # dung 706 doan tri thuc

Ban ATT&CK duoc ghim cung o enterprise-attack-20.1, ma bam sha256 ghi trong
labels/attack_version.txt. Lenh fetch_attack tu doi chieu, neu lech thi dung.

3.2. Bo du lieu nhat ky

Tai kho EVTX-to-MITRE-Attack:

    https://github.com/mdecrevoisier/EVTX-to-MITRE-Attack

Giai nen vao data/raw/evtx/. Ma bam cua tep nen duoc ghi trong
labels/evtx_dataset_version.txt de doi chieu.

Sau khi giai nen, manifest phai tim thay du 266 cua so.


================================================================================
4. KIEM TRA CAI DAT
================================================================================

Chay bo kiem thu. Khong can pytest, moi tep chay truc tiep duoc:

    python tests/test_label_schema.py      # 10/10 xanh
    python tests/test_no_path_leak.py      #  5/5 xanh
    python tests/test_grounding.py         #  8/8 xanh

Hoac chay ca ba cung luc neu da cai pytest:

    python -m pytest tests -q              # 23 xanh

Doi chieu ma bam cua tap kiem tra:

    python -m src.run --kiem-sha

Phai in ra KHOP. Neu khong khop nghia la tap kiem tra da bi doi, va moi con so
trong bao cao khong con tai lap duoc.


================================================================================
5. CHAY CAC PHEP DO
================================================================================

5.1. Duong co so tam thuong (khong goi mo hinh, chay vai giay)

    python -m src.measure.baselines

In ra sau duong co so tren 266 cua so, va nguong dat 25,3% macro duoc tinh tu
duong co so hop le manh nhat.

5.2. Do khau truy xuat (khong goi mo hinh, chay duoi mot giay)

    python -m src.measure.retrieval dev
    python -m src.measure.retrieval test

In ra hit@k o hai muc cham diem kem khoang tin cay.

5.3. Hai phep do bo sung o khau truy xuat (khong goi mo hinh)

    python -m src.measure.trong_so        # tam bien the danh trong so theo truong
    python -m src.measure.kenh_id         # kenh doi sanh Event ID rieng

5.4. Chay tron chuoi xu ly (CO goi mo hinh, cham)

Thu nhanh hai cua so truoc khi chay that:

    python -m src.run --config configs/B20.yaml --split dev --limit 2 --seed 99

QUAN TRONG: khi thu nhanh phai dung --seed 99. Ten tep ket qua sinh ra tu ngay,
ten cau hinh, bo du lieu, split va seed. Neu dung cung seed voi luot chay that
thi luot that se chay het gio roi moi chet o buoc ghi tep.

Chay day du mot luot:

    python -m src.run --config configs/A.yaml   --split dev  --seed 1
    python -m src.run --config configs/B20.yaml --split dev  --seed 1
    python -m src.run --config configs/B20.yaml --split test --seed 1

Thoi gian du kien tren CPU:
    cau hinh A   tap dev  (81 cua so)    khoang 30 phut
    cau hinh B20 tap dev  (81 cua so)    khoang 1 gio 30 phut
    cau hinh B20 tap kiem tra (185)      khoang 3 gio 30 phut

Ket qua ghi vao results/ theo dinh dang JSON, moi tep kem ma bam cau hinh, ma
commit, phien ban ATT&CK, ten mo hinh va seed.

5.5. Cong kiem soat tap kiem tra

Lenh --split test se TU CHOI chay neu chua co tep labels/GATE2_DA_MO.txt. Day
la co y: tap kiem tra chi duoc mo mot lan, sau khi da chot sieu tham so. Tep
danh dau nay da ton tai trong kho, ghi ngay mo la 12/11/2026 kem ly do.

5.6. Cac cau hinh co san trong configs/

    A.yaml      khong truy xuat, hoi tu tri nho mo hinh
    B.yaml      truy xuat phang, 8 ung vien
    B20.yaml    truy xuat phang, 20 ung vien  <- CAU HINH CHINH THUC
    B50.yaml    truy xuat phang, 50 ung vien  (da dung, qua cham)
    B20CH.yaml  nhu B20 nhung them huong dan phat hien vao loi nhac
    B20PH.yaml  nhu B20 nhung chi lay phan phat hien
    B20L.yaml   nhu B20 nhung dung mo hinh qwen2.5:14b
    C.yaml      truy xuat phan cap co loc Tactic
    C0.yaml     nhu C nhung bo xep hang lai

Bon cau hinh B20CH, B20PH, B20L, C deu da do va deu khong duoc chon. Ly do ghi
trong docs/README.md.


================================================================================
6. CHAY DEMO
================================================================================

6.1. Giao dien web (dung cho buoi bao ve)

    python -m src.giao_dien

Mo trinh duyet vao http://localhost:8000

Neu cong 8000 dang ban, chuong trinh tu chuyen sang 8080, 8765, 9123 hoac
51789. Dong in ra man hinh se cho biet cong nao dang duoc dung.

Dan noi dung mot cua so nhat ky vao o nhap roi bam chay. Giao dien hien hai cau
hinh canh nhau de so sanh, kem danh sach 20 ung vien va dong duoc chon.

LUU Y: moi lan chay mat khoang mot den hai phut vi mo hinh chay tren CPU. Giao
dien co man hinh cho kem dong ho dem, dung tuong la treo.

6.2. Chay mot cua so va in tung buoc

    python -m src.demo

Chay tron chuoi xu ly cho mot cua so va in ra tung buoc trung gian. Dung khi
can giai thich co che thay vi chi xem ket qua.

Che do phat lai vet da luu cung nam trong lenh nay, dung khi khong muon cho mo
hinh chay that.

6.3. Chuan bi truoc buoi demo

  - Bat ollama serve TRUOC it nhat mot phut, va chay thu mot luot de Ollama nap
    mo hinh vao bo nho. Luot dau tien luon cham hon han cac luot sau.
  - Ollama tu do mo hinh khoi bo nho sau vai phut khong dung. Neu giai lao lau
    thi chay lai mot luot thu truoc khi demo tiep.
  - Chuan bi san mot tep nhat ky de dan vao, de khong phai tim tai cho.


================================================================================
7. SU CO THUONG GAP
================================================================================

"ImportError: attempted relative import with no known parent package"
    Dang chay bang  python src/run.py
    Phai chay bang  python -m src.run
    Ma nguon dung import tuong doi nen bat buoc chay theo kieu module.

"Khong noi duoc toi Ollama o http://localhost:11434"
    Ollama chua chay. Mo mot cua so dong lenh khac va chay  ollama serve

"FileExistsError: khong ghi de ket qua cu"
    Da co tep ket qua cung ten. Doi --seed, hoac xoa tep cu trong results/.
    Khi thu nhanh thi dung --seed 99.

"Tap kiem tra chua duoc mo"
    Thieu tep labels/GATE2_DA_MO.txt. Day la cong kiem soat co y, dung tao tep
    do neu chua thuc su can mo tap kiem tra.

Ma bam tap kiem tra khong khop
    Danh sach cua so trong tap kiem tra da bi thay doi. Doi chieu voi
    labels/lich_su_chia_tap.md de biet ban chia nao dang dung.

Chay rat cham, moi cua so hon hai phut
    Kiem tra mo hinh co dang chay tren CPU khong bang  python -m src.generate.llm
    Tren may khong co GPU thi day la toc do binh thuong.
