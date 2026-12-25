# KẾ HOẠCH HOÀN THIỆN MỤC TIÊU GIA TĂNG TƯƠNG TÁC TIỆM GIẶT
### Trọng tâm: Giải bài toán "Khách hỏi → Mình phản hồi → Khách im lặng không tương tác lại"
*Page: Bí Quyết Giặt Sấy Dân Sinh (Kênh cộng đồng chia sẻ kiến thức — KHÔNG bán hàng) | Cập nhật: 25/12/2026 | Lộ trình 4 tuần: 25/12/2026 – 21/01/2027*

---

## PHẦN 1: CHẨN ĐOÁN GỐC RỄ — TẠI SAO MÌNH PHẢN HỒI RỒI NHƯNG KHÁCH IM LẶNG KHÔNG REP LẠI?

Khi khách hàng (chủ tiệm giặt) đã chủ động nhắn tin hỏi mà sau khi mình trả lời họ lại **"Đã xem" rồi im lặng**, nguyên nhân không nằm ở việc họ hết nhu cầu — mà nằm ở **cấu trúc tin nhắn phản hồi đang vô tình "đóng cửa" cuộc trò chuyện**.

Đối chiếu trực tiếp với các mẫu tin nhắn đang dùng trên Page (`Tin_Nhan_Tu_Dong_Cam_Nang_v3.md` & `auto_cam_nang.py`), có **6 "sát thủ diệt tương tác"** cần sửa ngay:

| # | "Sát thủ" đang làm khách im lặng | Biểu hiện thực tế trong tin nhắn hiện tại | Tâm lý thật của chủ tiệm khi đọc |
| --- | --- | --- | --- |
| **1** | **Đóng gói xong xuôi trong 1 tin (Premature Closure)** | Khách vừa hỏi 1 câu → Page trả lời đủ 3 nguyên nhân + gửi luôn trọn bộ 2 link Cẩm nang (61 trang + 49 trang = **110 trang**). | *"À đủ hết rồi, để tối rảnh mở file đọc."* → **Hết lý do để nhắn lại.** |
| **2** | **Đẩy khách thoát khỏi Messenger ngay tin #1 (Drive Exit Leak)** | Gửi link Google Drive ngay ở tin trả lời đầu tiên. | Khách bấm link → nhảy sang app Google Drive / trình duyệt → đọc vài giây rồi tắt máy → **không quay lại Messenger nữa.** |
| **3** | **Câu hỏi cuối kiểu "phỏng vấn / khai thác quy mô"** | *"Tiệm mình đang chạy mấy máy, chủ yếu giặt máy bao nhiêu kg ạ?"* | 1) Tay đang ướt/bận đứng máy → ngại gõ.<br>2) Hỏi số máy ngay tin đầu làm chủ tiệm **đề phòng tưởng sắp bị chào bán hàng!** |
| **4** | **Hỏi gộp 2 câu trong 1 dòng** | *"Bước xả cuối đang chạy nước lạnh hay nước ấm, và sấy khoảng bao nhiêu độ ạ?"* | Phải nghĩ 2 ý + gõ dài → tỷ lệ bỏ qua rất cao. |
| **5** | **Lý do để khách trả lời quá yếu (Không có lợi ích đổi lại)** | *"Em gợi ý phần nên đọc trước cho sát với tiệm mình."* | Chủ tiệm nghĩ tự mở mục lục xem cũng được, không thấy cần thiết phải trả lời lại. |
| **6** | **Không phân loại 4 kiểu khách & bỏ trống khung 24h vàng** | Khách bấm nút hỏi sẵn (lười gõ) bị trả lời y hệt khách chủ động xin file; khách "Seen" ở phút thứ 5 thì Page bỏ luôn, không có nhịp gợi chuyện lại trước khi hết 24h. | Mất 70% cơ hội kéo đối thoại sâu với tệp khách ấm đã tốn tiền Ads kéo vào hộp thư. |

> **Lưu ý phụ về vận hành kỹ thuật (để tránh mất tương tác oan):**
> Trong `M2_Messenger_Bot` hiện có bot cũ `auto_cam_nang.py` đang hay **gửi lặp lại 2 link cẩm nang** khi khách trả lời cỡ máy (*"Tiệm mình chạy 2 máy giặt cửa ngang"*) hoặc cảm ơn (*"Mình đã nhận được hàng"*). Cần tắt hẳn bot từ khóa cũ này và chỉ giữ 1 quy trình chuẩn (hoặc `Bot AI v2.1` + tư vấn tay) để không làm khách cụt hứng.

---

## PHẦN 2: BẢNG KẾ HOẠCH CHỈNH SỬA NHỊP ĐỐI THOẠI — TỪ "TRẢ LỜI Ồ ẠT" SANG "PHÁ BĂNG TỪ TỪ"

Vấn đề cốt lõi nhất khiến khách "Seen" rồi im lặng là **đùng một phát mình trả lời quá ồ ạt** (bắn liền 3–4 tin giải thích dài + menu + link ngay ở lượt đầu). Cảm giác đó rất giống bot/nhân viên trực tổng đài, khiến chủ tiệm ngại nói chuyện tiếp.

### 2.1. Bảng kế hoạch chỉnh sửa chi tiết (Trước vs Sau)

| Hạng mục chỉnh sửa | Cách làm cũ (Đang bị ồ ạt) | Chỉnh sửa mới (Phá băng chậm — Tự nhiên như người thật) | Mục tiêu đo lường |
| --- | --- | --- | --- |
| **1. Độ dài & số bong bóng Tin #1** | Bắn liền 3–4 bong bóng dài (100–180 từ), đọc mất 15–20 giây | **Chỉ 1–2 bong bóng siêu ngắn (tổng ≤ 35–40 từ)**, đọc trong 3 giây | Khách không bị ngợp, giữ nguyên cảm giác người thật chat |
| **2. Thứ tự Phá băng → Trả lời** | Vừa hỏi đã giảng ngay 3 nguyên nhân + gửi giải pháp ngay lượt 1 | **Nhịp 1: CHƯA giảng bài** — chỉ chào, đồng cảm 1 câu + hỏi lại 1 câu cực đời thường để khách mở lời trước. **Nhịp 2–3 mới giải thích & đưa mẹo.** | Tăng tỷ lệ khách rep lại sau Tin #1 lên **≥ 55%** |
| **3. Cách đặt câu hỏi mở đầu** | Đưa menu 1/2/3 dài dòng hoặc hỏi quy mô tiệm (*mấy máy, bao nhiêu kg?*) | Hỏi **1 câu chọn A hay B tự nhiên trong lời nói** (VD: *"Bên mình bị hết mùi ngay lúc lấy từ máy sấy ra, hay để qua hôm sau mới hết thế ạ?"*) | Chủ tiệm trả lời chỉ bằng 3–5 chữ, không cảm giác bị khảo sát/bán hàng |
| **4. Thời điểm gửi Link Cẩm nang** | Ném 2 link Drive (110 trang) ngay ở Nhịp 1 | **Hoãn gửi link tới Nhịp 3–4** (sau khi đã trò chuyện 2–3 lượt, trừ khi khách chỉ nhắn đúng 1 câu xin file) | Giữ khách ở lại trong Messenger, không bị thoát sang app Drive |
| **5. Ngôn từ & Giọng điệu** | Còn mùi giáo trình/bot (*hạt vi nang, liệt kê gạch đầu dòng*) | **100% lời 2 chủ tiệm ngồi uống nước nói chuyện nghề**, không gạch đầu dòng máy móc ở Nhịp 1 | Tăng thiện cảm, khách chủ động kể thêm ca khó ở tiệm |
| **6. Nhịp gỡ im lặng (6–22h)** | Im luôn nếu khách "Seen" không rep | Giờ thứ 6–10: 1 câu hỏi thăm nhẹ mời chụp ảnh vết bẩn. Giờ thứ 20–22: tặng 1 ảnh bảng tra 1 trang (Ma trận Vải × Tẩy) | Kéo lại **≥ 25%** khách bận tay đã "Seen" |

### 2.2. Lộ trình 4 nhịp hội thoại chuẩn (Chậm — Sâu — Thật)

| Nhịp | Thời điểm | Việc Page làm | Độ dài tối đa | Ví dụ câu chữ thực tế (Ca chăn mùa đông bay mùi) |
| --- | --- | --- | --- | --- |
| **Nhịp 1: PHÁ BĂNG** | Khách vừa nhắn câu đầu | Chào + đồng cảm 1 câu + hỏi đúng **1 câu A/B đời thường** về triệu chứng. **KHÔNG giảng bài, KHÔNG gửi link.** | 1–2 tin ngắn (≤ 40 từ) | *"Dạ chào anh/chị ạ. Mùa này giặt chăn đông đúng là hay bị bay mùi lắm. Bên mình là bị hết mùi ngay lúc lấy từ máy sấy ra, hay để qua hôm sau mới hết thế ạ?"* |
| **Nhịp 2: BẮT NHỊP** | Sau khi khách trả lời Nhịp 1 | Xác nhận đúng tình huống khách kể + hé đúng **1 nguyên nhân sát nhất** + hỏi thêm **1 chi tiết nhỏ** (nhiệt sấy / nguồn nước) để chỉ chuẩn. | 2 tin ngắn (≤ 70 từ) | *"À nếu lấy ra khỏi máy sấy đã hết mùi luôn thì hay do nhiệt sấy hơi cao hoặc nước xả chưa kịp thấm vì nước lạnh đó anh/chị.*<br>*Nhà mình sấy chăn thường để khoảng bao nhiêu độ ạ?"* |
| **Nhịp 3: GIẢI PHÁP** | Sau khi khách trả lời Nhịp 2 | Đưa **2–3 bước chỉnh thực chiến ngay trên máy** (gọn, áp dụng được ngay hôm nay). | 2–3 tin ngắn | *"Vậy anh/chị thử chỉnh lại 2 chỗ này xem mẻ sau khác hẳn luôn nhé: hạ sấy xuống 50–55 độ và hòa nước xả với chút nước ấm trước khi đổ khay..."* |
| **Nhịp 4: TẶNG QUÀ & GIỮ KẾT NỐI** | Sau khi khách thấy hiệu quả / đã thân | Gửi link trọn bộ Cẩm nang (Nước Giặt · Nước Xả · Vải & Hóa chất tẩy) hoặc ảnh bảng dán tường như quà tặng anh em cùng nghề. | 1–2 tin | *"Em gửi thêm anh/chị bộ cẩm nang tra nhanh + bảng ma trận vải & chất tẩy để lúc rảnh hoặc thợ mới đứng máy mở xem cho tiện nhé!"* |

---

## PHẦN 3: BỘ KỊCH BẢN ĐỐI THOẠI CHI TIẾT CHO 4 NHÓM KHÁCH (SO SÁNH CŨ vs MỚI)

### Nhóm A — Khách bấm nút câu hỏi sẵn từ quảng cáo / Ice-breaker (VD: *"Nước xả nào tốt cho chăn mùa đông?"*, *"Làm sao để chăn mềm và thơm?"*)
*(Đặc điểm: Khách bấm nhanh vì tò mò, độ lười gõ rất cao — nếu ném tường chữ + 2 link Drive là 85% im lặng!)*

- **❌ Cách cũ (đang làm khách im lặng):**
  Giải thích 3 nguyên nhân dài 6 dòng + dùng từ *"hương liệu tự do, hạt hương bọc vi nang"* + ném 2 link Drive + hỏi gộp *"nước lạnh hay ấm và sấy bao nhiêu độ?"*.
- **✅ Cách mới (3 bong bóng ngắn — giữ khách ở lại Messenger):**
  - *Tin 1:* "Dạ chào anh/chị ạ. Vụ đông nhiều tiệm bị cảnh giặt chăn xong sấy ra bay sạch mùi hoặc sờ hơi nhầy tay lắm."
  - *Tin 2:* "Thực ra nhiều khi không phải do nước xả kém đâu ạ, mà do 1 trong 2 lỗi rất nhỏ lúc xả và lúc sấy."
  - *Tin 3:* "Anh/chị bấm giúp em **1 số** để em chỉ đúng cách chỉnh nhanh nhất đỡ phải đọc dài nhé:
    **1** — Lấy ra khỏi máy sấy là hết mùi ngay
    **2** — Lúc mới sấy còn thơm, cất túi 1–2 hôm mới bay mùi
    **3** — Giặt xong chăn bị nhầy / đóng cặn khay xả"
- **Khi khách bấm `1`, `2` hoặc `3` (Nhịp 2):**
  → Trả lời đúng 3 dòng sát số khách chọn + gửi **1 ảnh bảng chỉnh nhiệt & định lượng 1 trang** (xem ngay trong Messenger, không thoát app) → hỏi tiếp đúng 1 câu dễ trả lời: *"Nhà mình sấy chăn thường để khoảng bao nhiêu độ ạ? (nhắn em 1 con số thôi ạ)"*.
- **Chỉ sau khi qua lại 2–3 nhịp (Nhịp 3):**
  → Lúc này khách đã tin tưởng → gửi link trọn bộ **Cẩm nang Nước Xả / Nước Giặt / Vải & Hóa chất tẩy** như món quà tặng thêm!

---

### Nhóm B — Khách chủ động nhắn xin file (VD: *"Gửi cẩm nang"*, *"GIẶT"*, *"Xin tài liệu"*)
*(Đặc điểm: Khách muốn nhận file ngay — phải gửi đúng lời hứa nhưng vẫn tạo lý do để họ nhắn lại!)*

- **✅ Cách mới (Trả file ngay + Móc câu chọn phần cần đọc nhất):**
  - *Tin 1:* "Dạ em gửi anh/chị bộ Cẩm nang giặt sấy miễn phí ạ (mở đọc thẳng trên điện thoại được luôn):
    📘 Cẩm nang Nước Giặt: `[Link]`
    📙 Cẩm nang Nước Xả: `[Link]`"
  - *Tin 2:* "Hai cuốn này hơn 100 trang nên đọc hết hơi lâu. Đợt này tiệm mình đang vướng nhất ca nào trong 3 ca này ạ? Anh/chị nhắn em **1 số**, em chụp đúng 1 trang cần dùng gửi thẳng qua đây cho nhanh:
    **1** — Chăn đông sấy mất mùi / nhầy xả
    **2** — Tốn nước giặt / căn ml cho máy lớn
    **3** — Tẩy ố vàng, rỉ sắt, mốc, áo lông vũ không hỏng vải *(mới bổ sung)*"

---

### Nhóm C — Khách hỏi ca khó cụ thể (VD: *"Áo lông vũ bị dồn bông"*, *"Vết rỉ sắt dính chăn trắng"*, *"Giặt sao cho không hỏng chăn?"*)
*(Đặc điểm: Khách đang có ca thật ở tiệm — đây là nhóm dễ tạo tương tác sâu nhất nếu biết mời gửi ảnh!)*

- **✅ Cách mới (Bắt bệnh nhanh 1 ý + Mời chụp ảnh thực tế):**
  - *Tin 1:* "Dạ ca này xử lý cẩn thận không là dễ hỏng vải/loang màu lắm ạ. Trước tiên anh/chị **tuyệt đối chưa cho vào máy sấy nóng** và **chưa chấm Javen** nhé!"
  - *Tin 2:* "Nếu đồ đang ở ngay tiệm, anh/chị **chụp nhanh 1 tấm ảnh vết bẩn + tem mác vải** gửi qua đây em nhìn chất vải rồi chỉ từng bước xử lý an toàn cho ạ."
  - *(Nếu khách chưa tiện chụp:)* "Hoặc anh/chị nhắn em biết đó là **vải trắng hay vải màu** (cotton / phao / len) là em chỉ luôn cách làm tại quầy ạ."

---

### Nhóm D — Kịch bản "Gỡ Im Lặng" khi khách ĐÃ XEM nhưng KHÔNG REP (Khung 24h vàng của Messenger)

| Thời điểm sau Tin #1 | Tình huống | Tin nhắn gỡ im lặng (Gửi đúng 1 lần/mốc — tuyệt đối không spam) |
| --- | --- | --- |
| **Giờ thứ 6 – 10**<br>*(Ví dụ: sáng khách nhắn, tối 20:00 gỡ)* | Khách đã xem Tin #1 nhưng bận tay chưa bấm số | *"Anh/chị ơi, ban ngày chắc tiệm đang đông đồ nên chưa kịp xem ạ? Có ca đồ khó nào (mốc, rỉ sắt, chăn bay mùi...) anh/chị cứ chụp ảnh gửi qua đây, em xem giúp hướng xử lý an toàn cho vải nhé!"* |
| **Giờ thứ 20 – 22**<br>*(Trước khi đóng cửa sổ 24h miễn phí)* | Khách vẫn im lặng sau nhịp 1 | *"Em gửi tặng thêm anh/chị **1 tấm ảnh Ma trận 10 loại vải × 7 nhóm hóa chất tẩy & 6 cặp CẤM pha chung** (bản mới bên em vừa làm gọn để in dán ngay bàn tẩy điểm cho thợ mới đỡ nhầm). Anh/chị lưu về máy phòng lúc cần nhé ạ!"* + **[Đính kèm ảnh 1 trang Ma trận từ Cẩm nang #3]** |

> **Tại sao Nhịp 20–22h cực hiệu quả?** Không hỏi gì khó chịu, chỉ tặng 1 tấm ảnh siêu hữu ích xem được ngay trong Messenger → rất nhiều chủ tiệm sẽ nhắn lại *"Cảm ơn em nhé, tiện cho anh hỏi thêm ca này..."* — mở lại cửa sổ 24h mới hoàn toàn tự nhiên!

---

## PHẦN 4: KẾ HOẠCH TRIỂN KHAI CHI TIẾT 4 TUẦN (25/12/2026 – 21/01/2027)

### 4.1. Lộ trình ngân sách & trọng tâm từng tuần (Nối tiếp kế hoạch 1,9 triệu T12)

| Tuần | Thời gian | Ngân sách Ads | Mục tiêu tương tác cụ thể | Hành động trọng tâm |
| --- | --- | --- | --- | --- |
| **Tuần 1** | 25/12 – 31/12<br>*(Khóa sổ T12)* | **160k/ngày** = 1.120k<br>(55k Follow · 30k Tệp ấm · 50k RMK Tin nhắn · 25k Video) | • **Tỷ lệ khách rep lại Tin #1 ≥ 45%**<br>• 6–8 khách nhắn tin mới từ Ads<br>• 4–6 bình luận ca khó mới | • Áp dụng ngay kịch bản **Đưa 1/2 — Giữ 1/2 + Bấm số 1/2/3** cho 100% hộp thư<br>• Chăm lại 5 khách nhắn từ 20–24/12 bằng Nhịp gỡ im lặng<br>• Đăng bài đầu tiên từ **Cẩm nang #3 (Ma trận Vải × Hóa chất tẩy)** |
| **Tuần 2** | 01/01 – 07/01<br>*(Cao điểm đồ đông)* | **120k/ngày** = 840k<br>(40k Tệp ấm Ca khó · 50k Tin nhắn · 30k Video) | • **Tỷ lệ rep lại Tin #1 ≥ 50%**<br>• **≥ 5 hội thoại đạt ≥ 3 lượt qua lại**<br>• 8–10 bình luận ca khó (Page + Hội/Nhóm) | • Chạy mạnh bài **6 cặp hóa chất CẤM pha chung** & **12 vết bẩn ác mộng**<br>• Đăng 3 bài Seeding nick cá nhân vào Hội/Nhóm Giặt Là<br>• Biến mỗi comment ca khó thành 1 bài giải pháp + tag tên khách |
| **Tuần 3** | 08/01 – 14/01<br>*(Đẩy sâu đối thoại)* | **120k/ngày** = 840k<br>(40k Tệp ấm · 50k Tin nhắn · 30k Video) | • **Tỷ lệ rep lại Tin #1 ≥ 55%**<br>• **≥ 40% khách chia sẻ tình trạng tiệm** (cỡ máy / nguồn nước / lỗi hay gặp)<br>• 12–15 khách nhắn tin mới | • Tung 2 Video thực nghiệm 45s (Rỉ sắt + Javen vs Axit; Tẩy Oxy nước lạnh vs nước ấm)<br>• Áp dụng **Nhịp gỡ im lặng giờ thứ 20** gửi ảnh Ma trận cho 100% khách "Seen" |
| **Tuần 4** | 15/01 – 21/01<br>*(Chuẩn hóa phễu 2027)* | **120k/ngày** = 840k<br>(30k Tệp ấm · 60k Tin nhắn RMK · 30k Video) | • **Tỷ lệ rep lại Tin #1 ≥ 60%**<br>• Tích lũy **≥ 20 hồ sơ chủ tiệm** rõ thông tin trong CRM<br>• Đủ **15+ bài giải pháp** cho kho Web 2027 | • Chạy RMK toàn bộ tệp tương tác 30 ngày tặng **Trọn bộ 3 Cẩm nang 2027**<br>• Tổng kết đối chiếu: mẫu mở đầu nào có tỷ lệ khách rep cao nhất → nhân bản sang Q1/2027 |

### 4.2. Lịch đăng bài 7 ngày/tuần (19:00 hằng ngày) — Thiết kế riêng để KÉO BÌNH LUẬN & INBOX 2 CHIỀU

| Thứ | Dạng bài | Chủ đề khai thác từ Bộ 3 Cẩm nang | Câu chốt kéo tương tác (Bắt buộc có lựa chọn 1 chạm) |
| --- | --- | --- | --- |
| **Thứ 2** | **Ảnh 1 trang dán tường** | *Ma trận 10 loại vải × 7 nhóm hóa chất tẩy* | *"Anh/chị chấm (.) hoặc nhắn **VẢI** em gửi ảnh bản nét in dán ngay bàn tẩy điểm nhé!"* |
| **Thứ 3** | **Cảnh báo gây tranh luận nghề** | *6 cặp hóa chất CẤM pha chung* (VD: Javen + Tẩy rỉ sắt khóa ố vĩnh viễn & sinh khí độc) | *"Tiệm anh/chị đã từng gặp nhân viên mới pha nhầm cặp số mấy chưa? Comment con số nhé!"* |
| **Thứ 4** | **Video thực nghiệm 45s** | Quay test thật: *Chấm Javen lên rỉ sắt vs Axit chuyên dụng* / *Giặt áo lông vũ đúng cách* | *"Muốn nhận bảng xử lý 12 vết bẩn khó nhất, nhắn **12** em gửi ảnh lưu điện thoại ạ!"* |
| **Thứ 5** | **Trả lời Ca Khó (Tag khách)** | Lấy 1 câu hỏi thật từ hộp thư/comment → viết bài giải pháp 3 bước dễ hiểu | Tag tên chủ tiệm + hỏi: *"Các bác chủ tiệm khác gặp ca này có mẹo nào hay hơn không?"* |
| **Thứ 6** | **Bài toán thực tế tiệm** | *Đong nước giặt bằng nắp can đang hao bao nhiêu tiền mỗi tháng?* | *"Comment cỡ máy tiệm đang chạy (10kg / 15kg / 20kg), em nhắn lại đúng mức ml chuẩn nhé!"* |
| **Thứ 7** | **Đồ khó mùa đông** | *Tại sao áo len co rút thành áo trẻ con & áo gió mất trượt nước?* | *"Nhà mình có hay nhận áo lông vũ/len không? Bấm **1** (Có nhiều) hoặc **2** (Ít) để tuần sau em làm tiếp video nhé!"* |
| **Chủ Nhật** | **Góc Hỏi Đáp Tuần (Bài ghim)** | Nhắc lại 5 nhóm trục trặc đánh số `1–5` + tổng hợp 3 ca hay nhất tuần | *"Tiệm mình tuần này vướng ca số mấy? Comment số (1–5) em lên bài giải chi tiết!"* |

### 4.3. Quy trình Seeding Hội/Nhóm Giặt Là (0đ Ads — 3 bài/tuần)

- **Cách làm:** Dùng nick cá nhân (không logo, không share link Page, không bán hàng), đăng vào khung `11:30` hoặc `20:30` tại các nhóm Chủ Tiệm Giặt Là.
- **3 mẫu kéo chủ tiệm chủ động nhắn tin trước:**
  1. **Mẫu chia sẻ bảng dán tường:** *"Em vừa làm gọn 1 tờ Ma trận 10 loại vải × 7 nhóm hóa chất tẩy & 6 cặp cấm pha chung để dán bàn tẩy điểm cho thợ mới đỡ đền áo khách. Bác nào cần bản ảnh nét không logo in ra dán thì chấm em gửi nhé."*
  2. **Mẫu hỏi đồng nghiệp:** *"Các bác làm tiệm lâu năm cho em hỏi: khách mang áo trắng vừa dính mốc vừa dính rỉ sắt, các bác tẩy rỉ sắt trước hay tẩy mốc trước để không bị ố vàng chết vải ạ?"*
  3. **Mẫu gom ca khó mùa đông:** *"Mùa chăn đông năm nay các tiệm hay gặp ca nào đau đầu nhất ạ? Bên em tuần rồi gặp mấy bác hỏi vụ sấy 60 độ bay mùi với áo lông vũ dồn bông, em đang tổng hợp lại thành 1 bộ hướng dẫn ngắn chia sẻ cho anh em."*

---

## PHẦN 5: BẢNG ĐO LƯỜNG KPI TƯƠNG TÁC & QUY TRÌNH RÀ SOÁT HÀNG TUẦN

Mỗi tối Chủ Nhật (21:00), mở hộp thư + `bot_crm.db` chấm đúng **6 chỉ số sống còn** này (tập trung đo **chất lượng tương tác 2 chiều**, không chạy theo số ảo):

| STT | Chỉ số KPI | Cách đo thực tế | Mức Đỏ (Cần sửa ngay) | Mức Xanh (Đạt chuẩn) |
| --- | --- | --- | --- | --- |
| 1 | **Tỷ lệ khách rep lại sau Tin #1 (Reply-Back Rate)** | Số khách nhắn lại ≥ 1 tin sau khi Page trả lời / Tổng khách nhắn mới | < 30% | **≥ 55%** |
| 2 | **Tỷ lệ hội thoại sâu (≥ 3 lượt qua lại)** | Số khách trò chuyện ≥ 3 nhịp / Tổng khách nhắn mới | < 15% | **≥ 35%** |
| 3 | **Tỷ lệ thành công của Nhịp gỡ im lặng (6–22h)** | Số khách "Seen" quay lại nhắn sau khi gửi ảnh bảng tra / Tổng số gửi | < 10% | **≥ 25%** |
| 4 | **Tỷ lệ khách tự chia sẻ tình hình tiệm** | Số khách nêu rõ cỡ máy / nguồn nước / vấn đề thật / Tổng inbox | < 20% | **≥ 35%** |
| 5 | **Tốc độ phản hồi Tin #1 (SLA)** | Thời gian từ lúc khách nhắn đến lúc nhận phản hồi đầu tiên | > 30 phút | **≤ 5 phút** *(08h–22h)* |
| 6 | **Số bình luận ca khó thật / tuần** | Tổng comment thật trên Page + Hội/Nhóm | < 3 ca/tuần | **≥ 8 ca/tuần** |

### Quy tắc A/B Test liên tục mỗi tuần
- Mỗi tuần chọn **2 cách đặt câu hỏi cuối khác nhau** ở Tin #1 (VD: Tuần 1 test *chọn số `1/2/3`* vs *mời gửi ảnh vết bẩn*).
- Cuối tuần so sánh trực tiếp **Tỷ lệ khách rep lại sau Tin #1**: giữ mẫu có tỷ lệ rep cao hơn, bỏ mẫu bị "Seen" nhiều.

---

## 3 VIỆC LÀM NGAY TRONG HÔM NAY (25/12/2026)

1. **Sửa ngay prompt của `Bot AI v2.1` (`ai_engine_v2.py`) & bộ mẫu trả lời tay** theo đúng nguyên tắc **Đưa 1/2 — Giữ 1/2 + Chọn số `1/2/3`** (bỏ hẳn việc ném 2 link Drive 110 trang ở Tin #1 và bỏ hỏi gộp 2 câu).
2. **Tạo 1 tấm ảnh "Ma trận 10 loại vải × 7 nhóm hóa chất tẩy & 6 cặp CẤM pha chung"** (rút gọn từ Cẩm nang #3) để:
   - Dùng làm ảnh gửi trong **Nhịp gỡ im lặng giờ thứ 20–22**,
   - Đăng bài mở màn kéo bình luận trên Page tối nay,
   - Dùng đi Seeding 0đ trong 2–3 Hội/Nhóm Giặt Là.
3. **Thử nghiệm ngay Nhịp gỡ im lặng trên 5 hội thoại gần nhất** (khách đã hỏi nhưng chưa rep tiếp) để đo thực tế tỷ lệ khách quay lại trò chuyện trong 24 giờ tới!
