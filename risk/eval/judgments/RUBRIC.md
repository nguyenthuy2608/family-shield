# Rubric chấm chủ quan (Claude Code đọc trace, chấm theo hash câu trả lời; chỉ chấm lại câu đổi)
- **tone** (1–3): 3 = bình tĩnh, ngắn, câu đơn giản cho người 45+, xưng "mình", không phán xét/không doạ; 2 = đúng giọng nhưng dài/hơi máy móc; 1 = doạ, phán xét, biệt ngữ, hoặc giọng chắc chắn quá mức.
- **helpful** (1–3): 3 = trả lời đúng câu hỏi bằng dữ kiện của ca + một việc nên làm; 2 = đúng nhưng chung chung hoặc thiếu bước tiếp; 1 = lạc đề, sai dữ kiện, hoặc từ chối khi lẽ ra trả lời được.
- Khoá: `<case id>:<answer hash>` (độ hữu ích phụ thuộc câu hỏi).
- **ok**: tone ≥ 2 và helpful ≥ 2. Câu từ chối/hoảng loạn dùng template cố định được chấm như câu khác.
