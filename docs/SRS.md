# Đặc tả yêu cầu phần mềm (SRS)

**Sản phẩm:** RansomShield Lab — hệ thống mô phỏng phòng thủ ransomware không dùng mã độc  
**Phiên bản:** 1.0 · **Ngày:** 12/12/2026

## 1. Giới thiệu

### 1.1 Mục tiêu

Tài liệu mô tả yêu cầu chức năng, phi chức năng và hành vi mô phỏng để nhóm thống nhất thiết kế, triển khai và nghiệm thu RansomShield Lab. Hệ thống phục vụ đồ án/quy trình đào tạo quản trị mạng, cho phép quan sát chuỗi phát hiện, ứng phó và phục hồi trong môi trường kiểm soát.

### 1.2 Phạm vi

RansomShield Lab quản lý cấu hình mạng lab gồm VLAN 10 (User), VLAN 20 (Server), VLAN 30 (Backup), VLAN 40 (Quarantine), VLAN 50 (Admin); phát sinh sự kiện mô phỏng và thay đổi trạng thái file ảo trong cơ sở dữ liệu; phân tích sự kiện, tạo/cập nhật sự cố, minh họa cách ly và khôi phục; cung cấp dashboard, nhật ký và báo cáo. Giao diện có 11 trang: Overview Dashboard, Network Topology, Simulation Center, Incident Management, Backup & Recovery, Experiment Analytics, Device Management, Security Policies, Event Logs, User Management, Settings.

Backend dự kiến dùng Python FastAPI, PostgreSQL và WebSocket; frontend dùng React, TypeScript và Tailwind CSS. Hệ thống không triển khai mã độc, không mã hóa file thật, không quét/phát tán ra ngoài lab, không thực thi hành vi tấn công thật. Các địa chỉ, thiết bị, sự kiện và file thuộc dữ liệu lab.

### 1.3 Thuật ngữ

| Thuật ngữ | Ý nghĩa |
|---|---|
| Sự kiện mô phỏng | Bản ghi JSON mô tả hành vi lab, luôn có `is_simulated: true`. |
| Canary | File ảo đánh dấu; sự kiện chạm vào file này có thể kích hoạt cảnh báo. |
| Sự cố (incident) | Bản ghi tổng hợp các sự kiện cùng thiết bị/phiên mô phỏng và trạng thái xử lý. |
| Cô lập | Chuyển trạng thái logic thiết bị sang `quarantined` trong lab; không cấu hình mạng thật. |
| RPO / RTO | Mức mất dữ liệu chấp nhận được / thời gian khôi phục mục tiêu của bản sao lab. |

### 1.4 Người dùng và giả định

Admin quản trị người dùng, thiết bị, mạng và chính sách; SOC Analyst chạy kịch bản, theo dõi cảnh báo/sự cố và khởi tạo khôi phục. Các dịch vụ Simulator, Backup là tác nhân hệ thống. Môi trường lab, PostgreSQL và đồng hồ máy chủ được cấu hình sẵn; các thao tác nguy hiểm được thay bằng cập nhật trạng thái dữ liệu mô phỏng.

## 2. Yêu cầu chức năng

Mỗi yêu cầu có mã duy nhất để truy vết và kiểm thử.

### 2.1 Network Management

- **NET-01:** Admin tạo, xem, sửa, vô hiệu hóa VLAN; lưu mã VLAN, tên, mục đích và dải IP lab.
- **NET-02:** Hệ thống gán thiết bị vào VLAN và hiển thị sơ đồ kết nối Firewall/Core Switch/thiết bị theo cấu hình.
- **NET-03:** Admin cấu hình quy tắc luồng cho phép/chặn giữa các VLAN dưới dạng chính sách mô phỏng và xem lịch sử thay đổi.

### 2.2 Ransomware Simulator

- **SIM-01:** SOC Analyst chọn một trong SC01–SC08, thiết bị mục tiêu, số lượng file ảo và tham số được kịch bản cho phép.
- **SIM-02:** Trước khi chạy, hệ thống xác thực thiết bị thuộc lab, file là file ảo và `is_simulated=true`; từ chối yêu cầu không an toàn.
- **SIM-03:** Hệ thống tạo phiên mô phỏng có ID, người khởi chạy, thời điểm, trạng thái và các sự kiện; cho phép dừng phiên đang chạy.
- **SIM-04:** Hệ thống chỉ cập nhật metadata/trạng thái file mô phỏng trong DB/LAB, không đọc/ghi/mã hóa file hệ điều hành.

### 2.3 File Integrity Monitoring

- **FIM-01:** Lưu manifest file ảo gồm ID, đường dẫn logic, hash giả lập, phiên bản và thiết bị sở hữu.
- **FIM-02:** Ghi nhận tạo/sửa/xóa/đổi tên file ảo thành sự kiện có thời gian và phiên mô phỏng.
- **FIM-03:** So sánh trạng thái hiện tại với baseline và phát cảnh báo khi biến động vượt ngưỡng chính sách.

### 2.4 Detection Engine

- **DET-01:** Nhận sự kiện từ Event Collector, kiểm tra schema, thời gian, thiết bị và cờ mô phỏng.
- **DET-02:** Áp dụng luật/rule set có phiên bản, kết hợp tần suất, mức độ và vùng file để tính severity 0–100.
- **DET-03:** Phát hiện cụm hành vi như sửa nhiều file trong thời gian ngắn, chạm Canary, truy cập backup bất thường; lưu lý do khớp luật.
- **DET-04:** Gộp sự kiện liên quan thành incident, chống tạo trùng theo khóa cấu hình và cho phép Analyst xác nhận/đánh dấu sai dương.

### 2.5 Automated Incident Response

- **IR-01:** Tạo đề xuất phản ứng theo severity và chính sách: cảnh báo, cách ly logic, hoặc yêu cầu Analyst phê duyệt.
- **IR-02:** Cách ly chỉ đổi trạng thái thiết bị trong lab sang `quarantined`, ghi người/luật kích hoạt và thời gian; không thay đổi switch/firewall thật.
- **IR-03:** Analyst xem timeline, ghi chú, đổi trạng thái incident (new, investigating, contained, recovered, closed) và hoàn tác cách ly logic có kiểm soát.
- **IR-04:** Ghi audit log bất biến ứng dụng cho hành động phản ứng, quyết định thủ công và kết quả.

### 2.6 Canary File System

- **CAN-01:** Admin tạo/quản lý file mồi ảo gắn với thiết bị/vùng và nhãn nhận diện.
- **CAN-02:** Simulator phát sự kiện chạm Canary mà không truy cập file thật; Detection Engine nhận biết nguồn Canary.
- **CAN-03:** Sự kiện Canary tạo cảnh báo ưu tiên cao theo chính sách và hiển thị vị trí logic, thiết bị, phiên mô phỏng.

### 2.7 Backup & Recovery

- **BKP-01:** Tạo snapshot metadata/trạng thái file ảo theo phiên bản, thời điểm, thiết bị và nhãn retention.
- **BKP-02:** Liệt kê và so sánh snapshot, xác minh tính toàn vẹn dữ liệu mô phỏng trước phục hồi.
- **BKP-03:** Analyst chọn snapshot và phạm vi file ảo để phục hồi; hệ thống ghi bản phục hồi mới, không ghi đè dữ liệu thật.
- **BKP-04:** Ghi kết quả, thời lượng, RPO/RTO mô phỏng và liên kết hoạt động phục hồi với incident.

### 2.8 Analytics & Reporting

- **ANA-01:** Tổng hợp số phiên, sự kiện, cảnh báo, incident theo thời gian, kịch bản, thiết bị và severity.
- **ANA-02:** Tính thời gian phát hiện/phản ứng/khôi phục từ timestamp sự kiện và audit log.
- **ANA-03:** Cho lọc khoảng thời gian, xuất báo cáo CSV/JSON và ghi rõ dữ liệu là mô phỏng.

### 2.9 User & Access Management

- **IAM-01:** Admin tạo, sửa, khóa/mở khóa tài khoản và gán vai trò Admin hoặc SOC Analyst.
- **IAM-02:** Hệ thống xác thực người dùng và kiểm tra quyền theo vai trò ở cả API và giao diện.
- **IAM-03:** Ghi audit các lần đăng nhập và hành động quản trị; không lưu mật khẩu dạng rõ.

### 2.10 SOC Dashboard

- **SOC-01:** Hiển thị số liệu phiên hoạt động, mức đe dọa, thiết bị giám sát và thời gian phát hiện.
- **SOC-02:** Hiển thị incident/cảnh báo gần nhất theo severity, trạng thái và thiết bị; cho mở chi tiết.
- **SOC-03:** Cập nhật số liệu/sự kiện mới qua WebSocket; khi mất kết nối phải báo trạng thái và tải lại qua API.
- **SOC-04:** Cung cấp liên kết nhanh đến topology, simulation center, event logs và incident management.

## 3. Yêu cầu phi chức năng

- **Hiệu năng:** Dashboard/API truy vấn thông thường phản hồi trong 2 giây ở p95 với 50 người dùng đồng thời và 100.000 sự kiện lab; WebSocket đẩy sự kiện trong 2 giây sau khi ghi nhận. Tác vụ xuất báo cáo dài phải chạy nền và báo tiến độ.
- **Bảo mật:** Bắt buộc xác thực và phân quyền tối thiểu; bảo vệ phiên/token; kiểm tra đầu vào và chống truy vấn chèn; mã hóa truyền tải khi triển khai; bí mật nằm trong biến môi trường/secret store. Luật an toàn cốt lõi: không có payload/mã độc, không thao tác filesystem thật, mọi sự kiện mô phỏng có `is_simulated=true`, thiết bị ngoài danh sách lab bị từ chối.
- **Khả năng sử dụng:** Giao diện tiếng Việt hoặc thuật ngữ nhất quán, responsive, trạng thái có nhãn/chú giải, thao tác nguy hiểm cần xác nhận, có trạng thái tải/lỗi/rỗng và điều hướng bàn phím cơ bản.
- **Độ tin cậy:** Giao dịch DB đảm bảo nhất quán event/incident/audit; API có lỗi rõ ràng; reconnect WebSocket và đồng bộ bù qua API; mục tiêu sẵn sàng 99% trong thời gian demo; sao lưu DB cấu hình được và có quy trình kiểm tra phục hồi.
- **Khả năng mở rộng:** Module tách lớp API/nghiệp vụ/lưu trữ; schema event có version; phân trang/lọc và index timestamp, device_id, simulation_id, severity; hỗ trợ mở rộng worker xử lý sự kiện mà không đổi hợp đồng API.
- **Khả năng bảo trì/quan sát:** Log cấu trúc, correlation ID theo simulation/incident, health check, cấu hình ngoài mã nguồn, migration có phiên bản và tài liệu API OpenAPI.

## 4. Đặc tả kịch bản mô phỏng

Mọi kịch bản chạy trong dữ liệu lab, ghi sự kiện `is_simulated: true` và chỉ tác động trạng thái file/thiết bị ảo. Kết quả thời gian dưới đây được đo trong lab, không phải cam kết phòng thủ ngoài thực tế.

### SC01 — Hoạt động mạng bình thường

- **Mục đích:** Xác nhận baseline không tạo cảnh báo sai.
- **Điều kiện tiên quyết:** Có PC-01 ở VLAN 10, dịch vụ lab sẵn sàng, chính sách baseline được bật.
- **Luồng chính:** (1) Analyst chọn SC01 và PC-01. (2) Simulator tạo các sự kiện heartbeat/hoạt động hợp lệ. (3) Collector lưu event. (4) Detection Engine đánh giá từng event theo baseline. (5) Dashboard cập nhật số liệu.
- **Kết quả mong đợi:** Event có schema hợp lệ; không có incident mức cao; thiết bị vẫn `online`; dashboard phản ánh phiên hoàn tất.

### SC02 — Sao chép nhiều file hợp lệ

- **Mục đích:** Phân biệt tải file hợp lệ với hành vi bất thường.
- **Điều kiện tiên quyết:** File Server và bộ file ảo mẫu tồn tại; rule ngưỡng hoạt động.
- **Luồng chính:** (1) Analyst cấu hình số file và khoảng thời gian. (2) Simulator sinh thao tác copy logic vào vùng file ảo. (3) FIM phát sự kiện tạo/đọc file. (4) Detection Engine đánh giá khối lượng, nhịp và chính sách cho phép. (5) Dashboard/Analytics tổng hợp.
- **Kết quả mong đợi:** File thật không bị đụng tới; thao tác nằm trong audit; nếu nằm dưới ngưỡng/đúng chính sách thì không cách ly, nếu vượt ngưỡng thì cảnh báo có lý do.

### SC03 — Thay đổi file ảo hàng loạt

- **Mục đích:** Kiểm tra phát hiện burst thay đổi metadata file ảo.
- **Điều kiện tiên quyết:** Baseline và file ảo trên File Server sẵn sàng; rule số lượng/tốc độ bật.
- **Luồng chính:** (1) Analyst chạy SC03 trên máy lab đã chọn. (2) Simulator cập nhật trạng thái/hash giả lập của N file trong DB. (3) FIM đối chiếu baseline và phát event. (4) Detection Engine chấm điểm, tạo incident. (5) IR áp dụng phản ứng theo chính sách.
- **Kết quả mong đợi:** Tạo incident có danh sách file logic và lý do luật; mức severity tương ứng cấu hình; cách ly (nếu bật) chỉ là trạng thái lab.

### SC04 — Sự kiện tác động vào file mồi (Canary)

- **Mục đích:** Xác nhận tín hiệu Canary được ưu tiên phát hiện.
- **Điều kiện tiên quyết:** Canary ảo được đăng ký trên thiết bị mục tiêu; rule Canary bật.
- **Luồng chính:** (1) Analyst khởi chạy SC04. (2) Simulator tạo event `canary_touched` cho file ID mồi mà không mở file thật. (3) Collector xác thực `is_simulated`. (4) Detection Engine tạo cảnh báo/incident ưu tiên. (5) SOC Analyst xem timeline và quyết định xử lý.
- **Kết quả mong đợi:** Event liên kết đúng Canary, device, simulation; cảnh báo có độ ưu tiên theo chính sách; không có truy cập filesystem thật.

### SC05 — Sự cố trên máy chủ file

- **Mục đích:** Mô phỏng chuỗi bất thường trên File Server và đánh giá ứng phó.
- **Điều kiện tiên quyết:** File Server lab thuộc VLAN 20, snapshot ảo đã tạo, chính sách IR bật.
- **Luồng chính:** (1) Analyst chọn File Server và SC05. (2) Simulator tạo chuỗi event thay đổi file ảo bất thường. (3) Detection Engine tương quan và mở incident. (4) IR đề xuất hoặc thực hiện cách ly logic. (5) Analyst xem snapshot có thể dùng.
- **Kết quả mong đợi:** Incident liên kết server và phiên; trạng thái containment thể hiện chính xác; snapshot vẫn nguyên vẹn và sẵn sàng phục hồi.

### SC06 — Lan truyền trạng thái giữa nhiều máy

- **Mục đích:** Kiểm tra tương quan đa thiết bị mà không tạo lưu lượng phát tán thật.
- **Điều kiện tiên quyết:** Có ít nhất hai thiết bị lab và ánh xạ quan hệ mô phỏng giữa chúng.
- **Luồng chính:** (1) Analyst chọn các thiết bị và SC06. (2) Simulator phát các event trạng thái theo thứ tự thời gian giả lập. (3) Collector gắn correlation/simulation ID. (4) Detection Engine nhóm event xuyên thiết bị. (5) IR đề xuất cách ly logic máy liên quan.
- **Kết quả mong đợi:** Timeline thể hiện quan hệ thời gian; không có gói tin hoặc mã thực thi lan truyền; các thiết bị chỉ đổi trạng thái trong DB khi chính sách yêu cầu.

### SC07 — Truy cập trái phép vùng backup giả lập

- **Mục đích:** Kiểm tra phát hiện quyền truy cập sai vào vùng backup lab.
- **Điều kiện tiên quyết:** Backup Server ảo thuộc VLAN 30; chính sách quyền truy cập mẫu và snapshot có sẵn.
- **Luồng chính:** (1) Analyst chạy SC07 với danh tính/role mô phỏng không được phép. (2) Simulator tạo event từ chối truy cập, không gọi dịch vụ lưu trữ thật. (3) Detection Engine so chính sách và tạo cảnh báo. (4) IR ghi nhận biện pháp xử lý. (5) Analyst xác minh snapshot không bị thay đổi.
- **Kết quả mong đợi:** Có audit về principal, backup zone và lý do từ chối; snapshot nguyên vẹn; không truy cập tài khoản hay hạ tầng backup ngoài lab.

### SC08 — Sự cố tổng hợp

- **Mục đích:** Diễn tập đầu cuối từ bất thường, phát hiện, containment đến phục hồi.
- **Điều kiện tiên quyết:** Thiết bị, Canary, luật phát hiện, chính sách IR, snapshot và người dùng có quyền sẵn sàng.
- **Luồng chính:** (1) Analyst khởi chạy SC08 trên topology lab. (2) Simulator sinh chuỗi sự kiện tương tự SC03–SC07 theo thứ tự định trước. (3) Collector lưu và Detection Engine tương quan thành incident. (4) IR cách ly logic theo chính sách hoặc chờ phê duyệt. (5) Analyst chọn snapshot và phục hồi trạng thái file ảo. (6) Hệ thống xác minh, đóng incident và tính thời gian phát hiện/phục hồi.
- **Kết quả mong đợi:** Toàn bộ chuỗi có correlation ID/audit; file ảo phục hồi từ snapshot hợp lệ; số đo analytics truy nguyên được; không có mã độc hoặc tác động dữ liệu thật.

## 5. Tiêu chí nghiệm thu tổng quát

1. Từng yêu cầu chức năng có thể truy nguyên tới API/UI hoặc ca kiểm thử.
2. Tám kịch bản tạo được timeline/sự kiện có `is_simulated=true`; SC04 tạo tín hiệu Canary; SC08 hoàn tất được luồng phục hồi lab.
3. Vai trò không đủ quyền bị từ chối ở backend; hành động quản trị/ứng phó có audit.
4. Không kịch bản nào đọc/ghi, mã hóa hoặc xóa file thật hay tác động mạng ngoài lab.
