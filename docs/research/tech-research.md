# Nghiên cứu công nghệ cho MoMo Tech Contest 2026

> Ngày kiểm tra: **2026-11-23** (giá, tên model, giới hạn free tier đều lấy trong ngày này; giá có thể đổi).
> Quy ước: mọi thông tin đều có link nguồn. **[CHƯA XÁC MINH]** = không kiểm chứng được từ nguồn gốc (nguồn chính thức), chỉ dùng tham khảo.
> Tài liệu này là input để thảo luận, chưa phải quyết định.

---

## 0. TL;DR (đọc trong 1 phút)

- **Hạn đăng ký đội: 23:59:59 ngày 27/11/2026** (còn 4 ngày). **Hạn nộp bài: 23:59:59 ngày 03/12/2026** (còn 10 ngày). Công bố top 5 ngày 08/12, chung kết trực tiếp tại TP.HCM ngày 11/12. ([Thể lệ, Điều 14](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Tiêu chí chấm: Sáng tạo · Chất lượng & mức độ hoàn thiện · Tiềm năng tác động.** Thể lệ **không công bố trọng số**; cách tính điểm do BGK thống nhất nội bộ. ([Thể lệ, Điều 18](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Được dùng LLM/API/thư viện/mô hình bên thứ ba** nếu có quyền sử dụng hợp pháp. Đề thi hiện tại không giới hạn ngôn ngữ hay mô hình. Phải khai báo "Tài sản có sẵn", nguồn dữ liệu và công cụ AI trong README. **Cấm nộp sản phẩm đã làm trước cuộc thi cho chính bài toán này.** ([Thể lệ, Điều 12, 28](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Sau hạn nộp bài không được cập nhật sản phẩm đang chạy tại link đã nộp, nhưng phải giữ nó chạy đến hết 11/12.** Vì vậy phải **tắt auto-deploy sau 03/12** và **tránh free tier có sleep hoặc DB tự hết hạn**. ([FAQ trên techday.momo.vn](https://techday.momo.vn/content/content.json), [Thể lệ, Điều 10, 31](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Không được chia sẻ mã nguồn cho đội khác trong thời gian thi**, nên để **repo GitHub ở chế độ private** đến sau 11/12. ([Thể lệ, Điều 28.6, 31.3](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Pháp lý:** Nghị định 13/2023 **đã được thay** bởi **Luật BVDLCN số 91/2025/QH15** (hiệu lực 01/01/2026) và **Nghị định 356/2025/NĐ-CP**. Ngoài ra **Luật Trí tuệ nhân tạo số 134/2025/QH15** có hiệu lực từ 01/03/2026 và yêu cầu minh bạch là "đang dùng AI" (chi tiết ở mục 4).

---

## 1. Thông tin cuộc thi (nguồn chính thức)

Nguồn: trang [techday.momo.vn](https://techday.momo.vn/). Nội dung trang được tải từ [content.json](https://techday.momo.vn/content/content.json), đề thi từ [exam.json](https://techday.momo.vn/content/exam.json) (công bố 20/11/2026), thể lệ ở [the-le-cuoc-thi.pdf](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf) (phiên bản 1.0, 13/11/2026).

### 1.1 Lịch trình (GMT+7)

| Mốc | Thời gian | Ghi chú |
|---|---|---|
| Mở đăng ký | 10:00 13/11/2026 | Trưởng nhóm đăng ký qua Google Form trên techday.momo.vn |
| Công bố đề | 10:00 20/11/2026 | Đã công bố |
| **Đóng đăng ký** | **23:59:59 27/11/2026** | Sau đó không đổi được thành viên |
| Hạn gửi câu hỏi làm rõ đề | 23:59:59 27/11/2026 | Gửi qua techday@mservice.com.vn; BTC trả lời công khai thành "FAQ chính thức" |
| **Hạn nộp bài** | **23:59:59 03/12/2026** | Nộp nhiều lần được, BTC chỉ chấm bản cuối |
| Công bố top 5 | 08/12/2026 | |
| Chung kết + trao giải | 11/12/2026 | The Adora Premium, TP.HCM. Đội phải có mặt đủ thành viên và tự trả chi phí đi lại |

Nguồn: [Thể lệ, Điều 7, 10, 13, 14, 15](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf).

### 1.2 Điều kiện và luật chơi chính

- **Đội và thí sinh:** đội 2–3 người, mỗi người chỉ thuộc 1 đội. Thành viên phải là sinh viên ĐH/CĐ tại Việt Nam, quốc tịch Việt Nam, từ đủ 18 đến 23 tuổi. Không được đang làm việc cho MoMo dưới bất kỳ hình thức nào, kể cả thực tập. ([Điều 4–6](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Vòng sơ loại:** mỗi bài được ít nhất 3 giám khảo chấm độc lập, chọn 5 đội vào chung kết. Chung kết là thuyết trình dựa trên **slide đã nộp, không được sửa**. ([Điều 19](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Ban giám khảo:** 7 người, đều là lãnh đạo hoặc chuyên gia của MoMo (CTO, Head of AI & Data, Research Scientist, Software Engineering, AI Engineering...). Nhóm này nặng về kỹ thuật và AI, nên sẽ hỏi sâu về kiến trúc và chất lượng AI. ([content.json, mục speakers](https://techday.momo.vn/content/content.json))
- **Giải thưởng:** Nhất 50tr, Nhì 30tr, Ba 20tr (đã gồm thuế). Thành viên top 3 được vào thẳng vòng Leadership Interview của MoMo Talent 2027. ([Điều 23](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf), [content.json](https://techday.momo.vn/content/content.json))
- **Công nghệ:** được dùng thư viện, dataset, mô hình, mã nguồn có sẵn nếu có quyền hợp pháp. Dữ liệu cá nhân hoặc doanh nghiệp phải ghi rõ trong README: nguồn, phạm vi và căn cứ được dùng (công khai, có giấy phép, có đồng ý hoặc đã ẩn danh). ([Điều 12](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Sở hữu trí tuệ:** bài thi thuộc về đội, nhưng MoMo được cấp quyền sử dụng không độc quyền, miễn phí, không thời hạn cho mục đích nghiên cứu và truyền thông. Phần nào không khai báo là "Tài sản có sẵn" sẽ bị coi là làm trong thời gian thi. ([Điều 27–28](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf))
- **Tài nguyên BTC cấp:** thể lệ có nhắc tới tài khoản cloud (AWS, Google Cloud...), API và dữ liệu "nếu có". Đề thi hiện **không nêu tài nguyên nào được cấp**. Nhà tài trợ là AWS và G-Asia Pacific. **[CHƯA XÁC MINH]** việc có cấp credit AWS cho đội hay không; nên hỏi BTC trước 27/11. ([Điều 11, 28.2](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf), [content.json](https://techday.momo.vn/content/content.json))

### 1.3 Đề thi (tóm tắt từ [exam.json](https://techday.momo.vn/content/exam.json))

- **Chủ đề:** "Imagine the Future Workspace (Human Centered. AI Powered)". Sản phẩm phải thuộc ít nhất 1 trong 3 nhánh: **Trợ lý AI** (mua sắm / cá nhân / thanh toán / bán hàng / tài chính), **An ninh mạng**, **Chống lừa đảo**.
- **Yêu cầu:** sản phẩm dùng được trực tuyến; BGK tự truy cập và dùng thử, không phụ thuộc máy local; AI là thành phần cốt lõi.
- **Bài nộp:**
  - PDF hướng dẫn 1 trang A4, có link và tài khoản test.
  - File .zip mã nguồn kèm README: cách chạy, công nghệ, Tài sản có sẵn, thư viện OSS, công cụ AI đã dùng.
  - Slide PDF tối đa 10 trang.
  - Video MP4 tối đa 3 phút, quay sản phẩm chạy thật.

### 1.4 Những gì KHÔNG tìm thấy
- Trọng số từng tiêu chí chấm: không công bố.
- "FAQ chính thức" về đề thi: chưa có tại thời điểm kiểm tra. BTC sẽ đăng sau khi nhận câu hỏi; hạn gửi câu hỏi là 27/11.
- Danh sách tài nguyên, API hoặc credit BTC cấp: không có trong đề.

### 1.5 Câu hỏi nên gửi BTC trước 23:59 ngày 27/11
1. Có cấp credit AWS hoặc tài nguyên nào không?
2. Có được dùng MoMo sandbox / test credential công khai trong sản phẩm không?
3. Sau 03/12 có được restart hoặc sửa lỗi hạ tầng (không đổi code) nếu server sập không?
4. Repo dùng LLM API trả phí thì có yêu cầu gì về việc BGK dùng thử không?

---

## 2. Công nghệ AI theo chủ đề (bối cảnh tiếng Việt)

### 2.1 LLM hosted API (giá USD / 1 triệu token, input / output)

| Nhà cung cấp | Model gợi ý | Giá | Ghi chú | Nguồn |
|---|---|---|---|---|
| Anthropic | Claude Haiku 5.5 | $0.10 / $0.50 (prompt ≤100K token) | Rẻ, hợp cho phân loại tin nhắn khối lượng lớn | [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) |
| Anthropic | Claude Sonnet 5.5 | $2 / $10 | Cân bằng, tool-use tốt cho agent | như trên |
| Anthropic | Claude Opus 5.5 | $4 / $20 | Mạnh nhất trong nhóm giá vừa | như trên |
| OpenAI | gpt-6-luna (mini) | $0.10 / $0.50 | | [OpenAI pricing](https://developers.openai.com/api/docs/pricing) |
| OpenAI | gpt-6.1-terra / gpt-6.2-sol | $1/$5 · $2/$10 | | như trên |
| Google | gemini-3.1-flash-lite | $0.25 / $1.50 | **Có free tier**, tiện để prototype | [Gemini pricing](https://aistudio.google.com/docs/pricing) |
| Google | gemini-3.8-flash | $0.75 / $3.75 (**tăng lên $1.50/$7.50 từ 01/01/2027**) | Có free tier | như trên |
| Google | gemini-3.1-pro-preview | $2 / $12 (prompt ≤200K) | Không có free tier | như trên |
| FPT AI Factory (VN) | gemma-4-31B-it / Qwen3.6-27B | $0.15/$0.45 · $0.30/$3.25 | Hạ tầng trong nước; có `Vietnamese_Embedding` $0.011 | [factory.fpt.ai/pricing](https://factory.fpt.ai/pricing) |

Lưu ý: free tier của Gemini có thể dùng dữ liệu để cải thiện sản phẩm của Google ([Gemini pricing](https://aistudio.google.com/docs/pricing)), nên **không đưa dữ liệu thật của người dùng vào free tier**. Với cả 3 hãng lớn, chất lượng tiếng Việt đều đủ tốt cho demo. Nên tự đánh giá trên 30–50 câu tiếng Việt về lừa đảo và tài chính của chính đội, vì bảng xếp hạng VMLU đã cũ (xem dưới).

### 2.2 LLM mở / LLM Việt

| Model | Kích thước | License | Nhận xét | Nguồn |
|---|---|---|---|---|
| Qwen3.5 / 3.6 / 3.8 | 0.8B–397B; bản 27B dense phổ biến | Apache-2.0 (bản flagship 3.8 dùng license riêng) | Qwen3.5 hỗ trợ "201 ngôn ngữ" | [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) |
| Gemma 4 | E2B, E4B, 12B, 26B-A4B (MoE), 31B | **Apache-2.0** | Pretrain trên hơn 140 ngôn ngữ | [Gemma 4 model card](https://gemma.ai/models/gemma-4/model-card/) |
| Llama 4 Scout / Maverick | 109B / 400B (17B active) | Llama 4 Community License | Nặng, không hợp đội nhỏ | [meta-llama](https://huggingface.co/meta-llama) |
| SeaLLMs-v3 | 1.5B, 7B | License riêng "seallms" (điều khoản thương mại [CHƯA XÁC MINH]) | Có tiếng Việt | [HF](https://huggingface.co/SeaLLMs/SeaLLMs-v3-7B-Chat) |
| Vistral-7B-Chat | 7B | afl-3.0, gated | Cũ (2024) | [HF](https://huggingface.co/Viet-Mistral/Vistral-7B-Chat) |
| PhoGPT-4B-Chat (VinAI) | ~4B | Card ghi apache-2.0, repo khác ghi bsd-3 (không nhất quán) | Thuần Việt nhưng cũ | [HF](https://huggingface.co/vinai/PhoGPT-4B-Chat) |
| Arcee-VyLinh | 3B | apache-2.0 | Nhỏ, dựa trên Qwen2.5-3B | [HF](https://huggingface.co/arcee-ai/Arcee-VyLinh) |
| Viettel VT-Super-120B | 120B MoE | License/API: [CHƯA XÁC MINH] | Chưa có giá công khai | [viettelai.vn](https://viettelai.vn/en/tin-tuc/viettel-trains-120-billion-parameter-vietnamese-sovereign-ai-model) |
| Zalo KiLM-13B | 13B | Đóng, không có trên HF | VMLU 66.07 | [zalo.me/en/post/kilm](https://zalo.me/en/post/kilm) |

- **Benchmark tiếng Việt VMLU:** [vmlu.ai/leaderboard](https://vmlu.ai/leaderboard). Bảng **đã cũ** (top là QwQ-32B, 03/2025), chưa có Qwen3.x hay Gemma 4.
- **Chạy model mở giá rẻ, không cần GPU riêng:**
  - Groq: có free plan ([rate limits](https://console.groq.com/docs/rate-limits)).
  - OpenRouter: có model free, 50 req/ngày ([pricing](https://openrouter.ai/pricing)).
  - Cloudflare Workers AI: 10.000 Neurons/ngày miễn phí, có gemma-4-26b-a4b và qwen3.8-27b ([pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)).
  - FPT AI Factory (bảng trên).
- **Kết luận cho 10 ngày:** **không tự host GPU**. Dùng API (Claude/GPT/Gemini hoặc FPT AI Factory). Model mở chỉ đáng dùng nếu muốn kể câu chuyện "dữ liệu không ra khỏi Việt Nam".

### 2.3 Giọng nói tiếng Việt (nếu chọn tính năng cảnh báo cuộc gọi)

**ASR (speech-to-text)**

| Lựa chọn | Thông tin | License / giá | Nguồn |
|---|---|---|---|
| PhoWhisper (VinAI) | tiny→large (1.55B); WER VIVOS 4.67 | BSD-3-Clause | [GitHub](https://github.com/VinAIResearch/PhoWhisper) |
| Whisper large-v3-turbo | 809M | MIT. Có bản hosted trên Groq và Cloudflare (~$0.0005/phút trên Workers AI) | [HF](https://huggingface.co/openai/whisper-large-v3-turbo), [CF pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| sherpa-onnx Zipformer-vi | ~70k giờ dữ liệu, bản int8 74 MB, chạy được trên CPU | License [CHƯA XÁC MINH] | [sherpa docs](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-transducer/zipformer-transducer-models.html) |
| ChunkFormer-Large-Vie | WER trung bình 8.31 | **CC BY-NC 4.0** (phi thương mại) | [HF](https://huggingface.co/khanhld/chunkformer-large-vie) |
| OpenAI gpt-4o-mini-transcribe / gpt-transcribe | $0.003 / $0.0045 mỗi phút | trả phí | [OpenAI pricing](https://developers.openai.com/api/docs/pricing) |
| Gemini 3.5 transcribe | $0.003/phút audio | có free tier | [Gemini pricing](https://aistudio.google.com/docs/pricing) |
| FPT.AI STT | hosted | "Liên hệ báo giá" | [docs.fpt.ai](https://docs.fpt.ai/docs/en/speech/documentation/stt-pricing) |
| Viettel AI STT | hosted | Không có bảng giá công khai | [viettelai.vn](https://viettelai.vn/en/speech-to-text) |

**TTS (text-to-speech)**

| Lựa chọn | Thông tin | License / giá | Nguồn |
|---|---|---|---|
| FPT.AI TTS | Miễn phí 100k ký tự/tháng | trả phí khi vượt | [FPT TTS pricing](http://docs.fpt.ai/docs/en/speech/documentation/tts-pricing/) |
| Gemini / OpenAI TTS | hosted | xem trang giá ở mục 2.1 | |
| TTS mở tiếng Việt (viXTTS, VietTTS, F5-TTS-Vietnamese) | | **Hầu hết NC (phi thương mại)** | [viXTTS](https://huggingface.co/capleaf/viXTTS), [F5-TTS-Vi](https://huggingface.co/hynt/F5-TTS-Vietnamese-ViVoice) |
| zalopay/vietnamese-tts | | CC-BY-4.0, chất lượng [CHƯA XÁC MINH] | [HF](https://huggingface.co/zalopay/vietnamese-tts) |

**Phát hiện giọng nói deepfake (anti-spoofing)**

- Model có sẵn:
  - AASIST, MIT, có pretrained weights ([GitHub](https://github.com/clovaai/aasist)).
  - W2V2-AASIST, EER 11.22% trên tập In-the-Wild ([HF](https://huggingface.co/SpeechAntiSpoofingBenchmarks/W2V2-AASIST)).
  - XLSR-SLS ([HF](https://huggingface.co/SpeechAntiSpoofingBenchmarks/XLSR-SLS)).
- Dữ liệu tiếng Việt:
  - **VSASV**: CC-BY-NC-4.0, gated, 69 GB ([HF](https://huggingface.co/datasets/hustep-lab/VSASV-Dataset)).
  - **SEA-Spoof**: 6 ngôn ngữ có tiếng Việt ([arXiv](https://arxiv.org/html/2509.19865v2)).
  - vietkemmai/Data_voice_AI_human_scam: chỉ dùng cho nghiên cứu ([HF](https://huggingface.co/datasets/vietkemmai/Data_voice_AI_human_scam)).
- **Cảnh báo quan trọng:** detector dùng nguyên bản cho kết quả **gần như đoán mò trên giọng TTS thương mại tiếng Việt**: EER 48.5%, giảm còn 0.01% sau khi fine-tune trên SEA-Spoof ([arXiv 2509.19865](https://arxiv.org/html/2509.19865v2)). Âm thanh điện thoại 8 kHz chưa có số đo [CHƯA XÁC MINH]. Kết luận: deepfake detection là **rủi ro cao trong 10 ngày**. Nếu làm thì trình bày như "điểm rủi ro phụ" kèm disclaimer, đừng biến nó thành giá trị lõi.

### 2.4 Chống lừa đảo / phishing: dữ liệu và API

**Dataset (license cho phép dùng):**

| Dataset | Nội dung | License | Nguồn |
|---|---|---|---|
| vietnamese_sms_dataset | 2.991 SMS tiếng Việt thật, đã ẩn danh | CC BY 4.0 | [HF](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset) |
| vi-fraud-bench-vi | 30.674 dòng lừa đảo/bình thường + 3 tập eval | CC0 | [Kaggle](https://www.kaggle.com/datasets/ngovanhh/vi-fraud-bench-vi) |
| Vietnamese_Scam_Conversation | hội thoại lừa đảo | Apache-2.0 | [HF](https://huggingface.co/datasets/hoang2501/Vietnamese_Scam_Conversation) |
| ReINTEL (VLSP 2020) | >10k bài MXH, nhãn tin đáng tin / không đáng tin | [CHƯA XÁC MINH] | [HF](https://huggingface.co/datasets/ReliableAI/ReINTEL) |
| PhiUSIIL | 235.795 URL (≈100k phishing) | CC BY 4.0 | [UCI](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) |
| PaySim | giao dịch mobile money giả lập | CC BY-SA 4.0 | [Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1) |
| Credit Card Fraud (ULB) | giao dịch thẻ, đã PCA | ODbL / DbCL | [Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) |

Tránh IEEE-CIS: luật cuộc thi Kaggle có thể giới hạn mục đích sử dụng [CHƯA XÁC MINH] ([rules](https://www.kaggle.com/competitions/ieee-fraud-detection/rules)).

**API reputation URL/IP:**

| Dịch vụ | Free | Điều khoản | Nguồn |
|---|---|---|---|
| **Google Web Risk** | 100.000 lookup/tháng miễn phí, sau đó $0.50/1.000 | Cho phép thương mại. **Nên chọn** | [pricing](https://cloud.google.com/web-risk/pricing) |
| Google Safe Browsing | miễn phí | **chỉ phi thương mại**; v4 đã deprecated, chuyển sang v5 | [docs](https://developers.google.com/safe-browsing/v4) |
| VirusTotal public | 4 req/phút, 500/ngày | **cấm dùng trong sản phẩm thương mại** | [docs](https://docs.virustotal.com/reference/public-vs-premium-api) |
| URLhaus (abuse.ch) | miễn phí, cần Auth-Key | fair use | [API](https://urlhaus.abuse.ch/api/) |
| urlscan.io | 5.000 scan public/ngày | | [pricing](https://urlscan.io/pricing/) |
| PhishTank | **đang tạm đóng đăng ký mới** | | [register](https://www.phishtank.com/register.php) |
| OpenPhish community / AbuseIPDB free | có | phi thương mại | [OpenPhish](https://openphish.com/terms.html), [AbuseIPDB](https://www.abuseipdb.com/legal) |

**Nguồn chính thức / cộng đồng ở Việt Nam:**

| Nguồn | Có gì | Máy đọc được? |
|---|---|---|
| [tinnhiemmang.vn/website-lua-dao](https://tinnhiemmang.vn/website-lua-dao) | ~125.608 địa chỉ lừa đảo (domain, ngày phát hiện, tổ chức bị giả mạo) | **Không có API.** Chỉ có HTML; điều khoản scraping [CHƯA XÁC MINH] |
| [chongluadao.vn](https://chongluadao.vn/database/denylist) | Extension, form báo cáo; danh sách đầy đủ chỉ cấp cho cơ quan và doanh nghiệp | **Không có API công khai**. ToS chỉ cho dùng cá nhân, phi thương mại ([ToS](https://chongluadao.vn/posts/termsofuse)). Các mirror trên GitHub đã ngừng ([vn-badsite-filter](https://github.com/curbengh/vn-badsite-filter)) |
| ais.gov.vn / canhbao.khonggianmang.vn | Không truy cập được (NXDOMAIN ngày 23/11). Nhiệm vụ ATTT đã chuyển sang Bộ Công an (A05) từ 01/03/2025 theo [NĐ 02/2025](https://vneconomy.vn/chuyen-nhiem-vu-bao-dam-an-toan-thong-tin-mang-tu-bo-thong-tin-va-truyen-thong-ve-bo-cong-an.htm) | Không. Cổng thay thế [CHƯA XÁC MINH] |
| VNeID (Bộ Công an) | Tố giác tội phạm trong app | Không có API, chỉ hướng dẫn người dùng ([VietnamPlus](https://www.vietnamplus.vn/nguoi-dan-co-the-phan-anh-to-giac-toi-pham-qua-ung-dung-vneid-post922705.vnp)) |
| SIMO (NHNN) | Hệ thống liên ngân hàng gắn cờ tài khoản nghi gian lận | Chỉ thành viên (ngân hàng, trung gian thanh toán) dùng được ([SBV](https://sbv.gov.vn/en/w/sbv622877)) |
| MoMo | Nhãn rủi ro xanh/vàng/đỏ cho tài khoản nhận khi chuyển tiền; báo cáo lừa đảo trong app | Không có API công khai ([MoMo blog](https://www.momo.vn/blog/cach-kiem-tra-so-tai-khoan-lua-dao-c198dt2856)) |

Hệ quả: không có API nhà nước để gọi. Muốn có dữ liệu Việt Nam thì **tự xây DB báo cáo cộng đồng (PostgreSQL)** và kết hợp Web Risk, URLhaus. Link người dùng sang tinnhiemmang.vn và VNeID để báo cáo.

### 2.5 An ninh mạng: tool mã nguồn mở ghép với LLM

| Tool | Dùng để | License | Nguồn |
|---|---|---|---|
| PyOD / scikit-learn IsolationForest | Phát hiện bất thường giao dịch / log | BSD | [PyOD](https://github.com/yzhao062/pyod) |
| Nuclei | Quét lỗ hổng theo template | MIT | [GitHub](https://github.com/projectdiscovery/nuclei) |
| OWASP ZAP | DAST web app | Apache-2.0 | [GitHub](https://github.com/zaproxy/zaproxy) |
| Trivy / OSV-Scanner | Quét dependency, container, secret | Apache-2.0 | [Trivy](https://github.com/aquasecurity/trivy), [OSV](https://github.com/google/osv-scanner) |
| Semgrep | SAST | LGPL-2.1 | [GitHub](https://github.com/semgrep/semgrep) |
| Suricata / Zeek | IDS / phân tích traffic | GPL-2.0 / BSD-3 | [Suricata](https://github.com/OISF/suricata), [Zeek](https://github.com/zeek/zeek) |
| Wazuh | SIEM/XDR (nặng, không hợp 10 ngày) | GPL-2.0 | [GitHub](https://github.com/wazuh/wazuh) |
| garak / promptfoo | Red-team và kiểm thử prompt injection cho chính app LLM của mình | Apache-2.0 / MIT | [garak](https://github.com/NVIDIA/garak), [promptfoo](https://github.com/promptfoo/promptfoo) |

LLM Guard đã **archived**, không nên dùng ([GitHub](https://github.com/protectai/llm-guard)). Mô hình thường gặp là để tool chạy và sinh output có cấu trúc, sau đó LLM giải thích, xếp mức ưu tiên và gợi ý cách sửa bằng tiếng Việt.

### 2.6 Trợ lý AI / agent: framework, tool-use, MCP, MoMo API

Thông tin release lấy qua GitHub API ngày 23/11/2026.

| Framework | License | Bản mới nhất | Ghi chú |
|---|---|---|---|
| [LangGraph](https://github.com/langchain-ai/langgraph) | MIT | 1.2.24 (20/11/2026) | Agent dạng graph, có human-in-the-loop |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | MIT | v0.25.0 (18/11/2026) | |
| [Google ADK](https://github.com/google/adk-python) | Apache-2.0 | v2.15.0 (19/11/2026) | |
| [Pydantic AI](https://github.com/pydantic/pydantic-ai) | MIT | v2.71.0 (19/11/2026) | Python, typed, nhẹ |
| [Vercel AI SDK](https://github.com/vercel/ai) | Apache-2.0 | (monorepo, cập nhật 23/11/2026) | TypeScript, streaming UI tốt |
| [Claude Agent SDK (Python)](https://github.com/anthropics/claude-agent-sdk-python) | MIT | v0.2.187 (20/11/2026) | |
| [Model Context Protocol](https://github.com/modelcontextprotocol/modelcontextprotocol) | Đang chuyển MIT → Apache-2.0 | spec 2026-07-28 | Chuẩn mở để expose "tool" cho agent |

Với 10 ngày, khuyến nghị **không cần framework nặng**. Gọi thẳng SDK của nhà cung cấp LLM, dùng tool-use / structured output, và giữ logic nghiệp vụ ở backend (tool là các hàm backend có kiểm quyền). Framework chỉ đáng dùng khi có nhiều bước và cần human-in-the-loop (LangGraph hoặc Pydantic AI). Một điểm trình bày tốt với BGK là "AI đề xuất, người duyệt": với mọi hành động có tiền, agent phải hỏi xác nhận trước.

**MoMo Payment API (developers.momo.vn):**
- Trang tài liệu **chặn truy cập tự động (HTTP 403)** nên không đọc trực tiếp được. Các URL tài liệu thấy qua tìm kiếm:
  - [One-Time Payments](https://developers.momo.vn/v3/docs/payment/api/wallet/onetime/)
  - [Test Instructions](https://developers.momo.vn/v3/docs/payment/onboarding/test-instructions/)
  - [Collection Link](https://developers.momo.vn/v3/docs/payment/api/collection-link/)
  - [Account Binding / pay-with-token](https://developers.momo.vn/v3/docs/payment/api/wallet/pay-with-token/)
  - [Postman](https://developers.momo.vn/v3/docs/payment/api/other/postman/)
- **Sandbox:** endpoint `https://test-payment.momo.vn/v2/gateway/api/create`, ký HMAC-SHA256. Repo mẫu chính thức [momo-wallet/payment](https://github.com/momo-wallet/payment) (Python/Node/Go/PHP/C#/Ruby) có sẵn bộ partnerCode/accessKey/secretKey test công khai. Repo cập nhật lần cuối 02/2023, nên việc bộ credential này còn chạy hay không là **[CHƯA XÁC MINH]**. Nếu dùng vẫn phải đặt trong `.env`, không hardcode.
- Thanh toán trên sandbox cần **app MoMo bản test** thay cho app trên store ([Test Instructions](https://developers.momo.vn/v3/docs/payment/onboarding/test-instructions/), theo kết quả tìm kiếm). BGK khó tự thanh toán thật, nên trong demo chỉ dùng tới bước "tạo link/QR thanh toán sandbox + nhận IPN", và quay video luồng thanh toán.
- Không tìm thấy MCP server hay API AI chính thức nào của MoMo.

---

## 3. Hạ tầng deploy cho sản phẩm "BGK tự dùng được"

**Ràng buộc từ thể lệ:**
- Sản phẩm phải chạy liên tục từ 03/12 đến hết 11/12.
- Không được cập nhật sản phẩm sau 03/12.

Vì vậy cần **tránh sleep/cold start dài**, **tránh DB tự hết hạn**, và **khoá deploy sau hạn nộp**.

### 3.1 Backend hosting

| Nền tảng | Free tier | Giữ always-on ~3 tuần | Nguồn |
|---|---|---|---|
| Render | Free web service **ngủ sau 15 phút**, khởi động lại mất ~1 phút. **Không hợp** cho BGK | Starter $7/tháng (~$5 cho 3 tuần) | [render.com/docs/free](https://render.com/docs/free) |
| Railway | Trial $5; free plan ngủ sau 5–10 phút | Hobby $5/tháng, always-on | [railway.com/pricing](https://railway.com/pricing) |
| Fly.io | Có $5/tháng usage sau khi thêm thẻ | shared-cpu 256MB ~$2.19/30 ngày | [docs.fly.io/about/pricing](https://docs.fly.io/about/pricing) |
| Google Cloud Run | 2M request/tháng miễn phí, scale-to-zero | min-instances=1 để giữ ấm; giá cụ thể [CHƯA XÁC MINH] | [free tier](https://docs.cloud.google.com/free/docs/free-cloud-features) |
| Koyeb | 1 instance free, ngủ sau 1h | eco-nano $1.61/tháng (có Singapore) | [docs](https://www.koyeb.com/docs/reference/instances) |
| Vercel Hobby | Function tối đa 300s; **chỉ dùng cá nhân/phi thương mại**; không kết nối được repo thuộc GitHub org | hợp cho frontend | [hobby](https://vercel.com/docs/plans/hobby), [limits](https://vercel.com/docs/limits) |
| Cloudflare Workers/Pages | 100k req/ngày, CPU 10ms | hợp cho frontend / edge | [pricing](https://developers.cloudflare.com/workers/platform/pricing/) |

### 3.2 PostgreSQL

| Dịch vụ | Free | Rủi ro | pgvector | Nguồn |
|---|---|---|---|---|
| **Neon** | 0.5 GB, 100 CU-giờ/tháng; có region Singapore | Scale-to-zero sau 5 phút, query đầu bị cold start (cần ping giữ ấm) | Có | [pricing](https://neon.com/pricing), [regions](https://neon.com/docs/introduction/regions) |
| Supabase | 500 MB DB + 1 GB storage | **Tạm dừng sau 7 ngày không hoạt động** | Có | [pricing](https://supabase.com/pricing) |
| Render Postgres free | 1 GB | **Hết hạn sau 30 ngày** | Có | [render free](https://render.com/docs/free) |
| Railway Postgres | tính theo usage | always-on trên Hobby; image mặc định không có pgvector | dùng template | [docs](https://docs.railway.com/databases/postgresql) |

### 3.3 Object storage và CI/CD

- **Cloudflare R2:** 10 GB miễn phí, **egress miễn phí** ([pricing](https://developers.cloudflare.com/r2/pricing/)). Nên chọn; DB chỉ lưu object key.
- **Supabase Storage:** 1 GB ([pricing](https://supabase.com/pricing)).
- **GitHub Actions:** repo private dùng GitHub Free có khoảng 2.000 phút Linux/tháng ($12 compute), repo public thì free ([docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions)). Repo **phải private** trong thời gian thi (mục 1.2), mức free này vẫn đủ.
- **Auto-deploy khi push:** Render, Railway, Vercel đều hỗ trợ. **Sau 03/12 phải tắt auto-deploy hoặc khoá branch `main`.** Nộp bài chính thức bằng tag `submission-2026-12-03`.
- **AWS Free Tier hiện tại:** $100 credit khi đăng ký, kiếm thêm tối đa $100; tài khoản free tồn tại 6 tháng ([aws.amazon.com/free](https://aws.amazon.com/free/)). Credit riêng cho thí sinh: [CHƯA XÁC MINH].

### 3.4 Tài khoản test cho BGK
- Tạo tài khoản bằng seed script, đọc mật khẩu từ biến môi trường. Tài khoản có role thường (không phải admin), chỉ chứa **dữ liệu giả lập**, và có job reset hằng đêm.
- Rate limit ở backend theo user và IP (ví dụ 20 lần gọi LLM/phút). Giới hạn kích thước file upload.
- Key LLM chỉ để ở backend, trong project/workspace riêng có **hard spend limit**:
  - OpenAI: project spend limit ([help](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform)).
  - Anthropic: workspace spend limit ([docs](https://platform.claude.com/docs/en/manage-claude/workspaces)).
- Sau 11/12 thì rotate key.
- Thiết lập uptime monitor (ví dụ ping /health mỗi 5 phút) để vừa biết sớm khi sập, vừa giữ ấm Neon.

---

## 4. Pháp lý dữ liệu cá nhân và AI (áp dụng cho tin nhắn, audio cuộc gọi, giao dịch)

Không đọc được thuvienphapluat.vn (403) và vbpl.moj.gov.vn (lỗi DNS). Nội dung dưới đây dựa trên **luatvietnam.vn** (bản sao văn bản) và tóm tắt của EY; số điều cụ thể nên đối chiếu lại với văn bản gốc.

| Văn bản | Trạng thái | Nguồn |
|---|---|---|
| NĐ 13/2023/NĐ-CP | **Đã bị thay thế** từ 01/01/2026 | [luatvietnam – NĐ 356](https://luatvietnam.vn/dan-su/nghi-dinh-356-2025-nd-cp-quy-dinh-chi-tiet-luat-bao-ve-du-lieu-ca-nhan-422896-d1.html) |
| **Luật BVDLCN số 91/2025/QH15** | Thông qua 26/06/2025, **hiệu lực 01/01/2026** | [luatvietnam](https://luatvietnam.vn/tin-van-ban-moi/da-co-luat-bao-ve-du-lieu-ca-nhan-2025-so-91-2025-qh15-186-102925-article.html) |
| **NĐ 356/2025/NĐ-CP** | Hướng dẫn Luật 91, hiệu lực 01/01/2026 | [luatvietnam](https://luatvietnam.vn/dan-su/nghi-dinh-356-2025-nd-cp-quy-dinh-chi-tiet-luat-bao-ve-du-lieu-ca-nhan-422896-d1.html), [EY](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan) |
| NĐ 330/2026/NĐ-CP (xử phạt) | Hiệu lực khoảng 19/08/2026; mức phạt theo báo chí [CHƯA XÁC MINH với văn bản gốc] | [VOV](https://vov.vn/chinh-tri/tu-1982026-tu-y-thu-thap-xu-ly-du-lieu-ca-nhan-bi-phat-toi-70-trieu-dong-post1326424.vov) |
| **Luật Trí tuệ nhân tạo số 134/2025/QH15** | Thông qua 10/12/2025, **hiệu lực 01/03/2026** | [luatvietnam EN](https://english.luatvietnam.vn/law-no-134-2025-qh15-dated-december-10-2025-of-the-national-assembly-on-artificial-intelligence-422299-doc1.html) |

**Điểm liên quan trực tiếp đến sản phẩm:**

- **Dữ liệu nhạy cảm** (NĐ 356, Điều 4.1) gồm:
  - lịch sử giao dịch và thông tin tài khoản/thẻ;
  - vị trí;
  - sinh trắc học;
  - dữ liệu hành vi trên dịch vụ viễn thông và liên lạc trực tuyến (nhiều khả năng bao gồm tin nhắn và nhật ký cuộc gọi).
  - Giọng nói không được nêu đích danh; có thể bị xếp vào nhóm sinh trắc học [CHƯA XÁC MINH].
- **Đồng ý:** im lặng không được coi là đồng ý. Phải xin đồng ý theo từng mục đích, cấm ô tick sẵn, và phải lưu lại bằng chứng đồng ý ([EY – NĐ 356](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan)).
- **Miễn trừ cho startup/doanh nghiệp nhỏ** (5 năm, NĐ 356 Điều 41) **không áp dụng** nếu trực tiếp xử lý dữ liệu nhạy cảm. Một app đọc tin nhắn, giao dịch hay audio vì vậy vẫn chịu đủ nghĩa vụ khi làm thật.
- **Phạt** (Luật 91, Điều 8): tối đa 5% doanh thu năm trước với vi phạm chuyển dữ liệu xuyên biên giới; tối đa 3 tỷ đồng với vi phạm khác ([lsvn.vn](https://lsvn.vn/nhung-quy-dinh-dang-chu-y-trong-luat-bao-ve-du-lieu-ca-nhan-2025-a167608.html)).
- **Gọi API LLM nước ngoài là chuyển dữ liệu xuyên biên giới.** Khi làm thật cần hồ sơ đánh giá; trong demo thì dùng dữ liệu giả lập.
- **Luật AI** (Luật 134, Điều 11): người dùng phải biết mình đang tương tác với AI, và nội dung (kể cả audio) do AI tạo ra phải được gắn nhãn.

**Việc cần làm cho bản demo** (khuyến nghị, không phải tư vấn pháp lý):
1. Chỉ dùng **dữ liệu giả lập** (giao dịch giả, audio tạo bằng TTS, tin nhắn mẫu từ dataset có license) và ghi rõ trong README (theo thể lệ Điều 12.4).
2. Màn hình đồng ý: tách theo mục đích, không tick sẵn, lưu log có version và timestamp.
3. Gắn nhãn "Kết quả do AI tạo" và cho phép người dùng yêu cầu người xem lại.
4. Che (mask) số điện thoại, số tài khoản và tên trước khi gửi lên LLM. Không lưu audio gốc sau khi đã chuyển thành văn bản.
5. Dùng soft delete kèm job xoá vĩnh viễn dữ liệu demo sau cuộc thi. Đặt server và DB ở Singapore để giảm độ trễ.

---

## 5. Gợi ý hướng đi

Các hướng dưới đây được xếp theo **mức khả thi cho đội 2–3 người trong khoảng 9 ngày code**, có xét thêm mức độ AI là lõi và độ khớp với MoMo. Stack chung cho cả 5 hướng:
- Backend: FastAPI hoặc NestJS.
- Frontend: Next.js.
- DB: PostgreSQL trên Neon, region Singapore, có pgvector.
- Storage: Cloudflare R2.
- Hạ tầng: backend trên Railway Hobby hoặc Render Starter; frontend trên Vercel hoặc Cloudflare Pages; GitHub private + Actions.
- LLM: Claude Haiku 5.5 hoặc gemini-flash-lite cho phân loại khối lượng lớn; Claude Sonnet 5.5 hoặc gpt-6.2-sol cho phần suy luận và giải thích.

| # | Hướng | Khả thi | AI-core | Khớp MoMo | Stack riêng / ghi chú |
|---|---|---|---|---|---|
| 1 | **"Hỏi trước khi chuyển"**: trợ lý kiểm tra lừa đảo đa kênh. Người dùng dán tin nhắn, link, ảnh chụp màn hình hoặc mô tả tình huống; hệ thống trả về điểm rủi ro, giải thích vì sao bằng tiếng Việt, việc nên làm ngay và cách báo cáo (tinnhiemmang, VNeID, MoMo) | Cao | Cao: LLM đa phương thức đọc ảnh và phân loại theo kịch bản lừa đảo Việt Nam | Cao: bổ sung cho nhãn rủi ro khi chuyển tiền của MoMo | LLM multimodal + Google Web Risk + URLhaus + DB báo cáo cộng đồng; eval trên vietnamese_sms_dataset / vi-fraud-bench-vi. **Rủi ro: nhiều đội làm tương tự** (trên GitHub đã có repo công khai của đội khác, ví dụ [ShiftGen](https://github.com/Nor262/ShiftGen---MoMo-Tech-Contest)). Cần một góc riêng, ví dụ tập trung vào lừa đảo việc làm/học bổng cho sinh viên hoặc chế độ "người thân lớn tuổi" |
| 2 | **Copilot cho đội vận hành chống gian lận** (khớp nhất với "Future Workspace của đội fintech"). Phát hiện giao dịch bất thường, sau đó LLM tóm tắt case, giải thích lý do, đề xuất hành động; có hàng đợi xử lý cho người duyệt | Trung bình–cao | Cao: ML phát hiện bất thường + LLM điều tra và giải thích | Rất cao (góc nhìn nội bộ MoMo) | PaySim + IsolationForest/PyOD + LLM tool-use (truy vấn DB qua hàm backend có kiểm quyền). Dễ demo cho BGK vì dữ liệu giả lập hoàn toàn. Rủi ro: người dùng cuối là nhân viên nội bộ, phải thuyết phục được tiêu chí "tác động quy mô lớn" |
| 3 | **Trợ lý bán hàng cho tiểu thương**, kèm chống "bill chuyển khoản giả". Trợ lý trả lời khách, tạo link/QR MoMo (sandbox), và khi khách gửi ảnh chụp chuyển khoản thì đối chiếu với IPN thật từ MoMo, cảnh báo nếu ảnh giả | Trung bình | Cao (agent + vision) | Cao (merchant MoMo) | MoMo sandbox (HMAC, IPN) + LLM vision + tool-use. Kết hợp 2 nhánh "Trợ lý bán hàng" và "Chống lừa đảo". Rủi ro: sandbox credential còn chạy hay không [CHƯA XÁC MINH], BGK không tự thanh toán được |
| 4 | **Trợ lý tài chính / thanh toán theo ngôn ngữ tự nhiên** (chia tiền nhóm, ngân sách, dự báo chi tiêu, nhắc nợ), agent đề xuất và người duyệt | Trung bình | Trung bình–cao | Cao | LLM tool-use + Postgres. Dễ bị coi là "chatbot thêm vào app" nếu AI không thực sự hành động; cần có một luồng "agent hành động thay người" rõ ràng |
| 5 | **Cảnh báo cuộc gọi lừa đảo**: upload hoặc ghi âm cuộc gọi, ASR tiếng Việt, LLM nhận diện kịch bản lừa đảo, thêm điểm deepfake giọng nói | Thấp–trung bình | Rất cao | Cao | Whisper-turbo/PhoWhisper (Groq, Cloudflare) + LLM + W2V2-AASIST. **Rủi ro cao:** detector deepfake gần như đoán mò trên tiếng Việt nếu không fine-tune; audio là dữ liệu nhạy cảm; demo trên web khó giống cuộc gọi thật. Hợp để làm tính năng phụ cho hướng 1 (upload file ghi âm) |

Hướng 1 hoặc 2 là an toàn nhất về tiến độ. Hướng 2 khớp sát nhất với chủ đề "thay đổi cách đội ngũ fintech làm việc". Hướng 1 dễ gây ấn tượng với số đông nhưng phải có điểm khác biệt.

---

## 6. Những điều chưa xác minh được

- Trọng số tiêu chí chấm (không công bố) và FAQ chính thức về đề (chưa đăng).
- BTC hoặc nhà tài trợ AWS có cấp credit hay tài nguyên cho đội không.
- Nội dung trực tiếp của developers.momo.vn (bị chặn 403). Bộ credential sandbox trong repo mẫu (cập nhật 02/2023) còn hoạt động không.
- Giá cụ thể của Google Cloud Run min-instance, Google Cloud STT tiếng Việt; giá API Viettel AI và Zalo.
- License: sherpa-onnx Zipformer-vi, ReINTEL, SeaLLMs (điều khoản thương mại), Viettel VT-Super-120B.
- Detector deepfake trên âm thanh điện thoại 8 kHz tiếng Việt: chưa có số đo.
- Số điều cụ thể của Luật 91/2025, NĐ 356/2025 và mức phạt NĐ 330/2026 (đối chiếu qua luatvietnam.vn, EY, báo chí; chưa đọc từ cổng văn bản chính thức). Giọng nói có thuộc "dữ liệu sinh trắc học" hay không.
- Cổng cảnh báo lừa đảo kế nhiệm ais.gov.vn / khonggianmang.vn sau khi chuyển sang Bộ Công an.
