import json,pathlib
p=pathlib.Path(__file__).resolve().parents[1]
base='https://github.com/nhanlt2007/nhanlt2007/blob/264960407a6d45981d532af213f4d73a8b04108f/'
sources=dict(S='study/README.md',M='study/results/metrics.json',P='study/results/predictions.csv',B='study/benchmark.py',G='study/gradient.md',T='digits.py',L='docs/loss.js',V='study/verify.py')
docs=[]
def add(key,src,title,answer):
 docs.append(dict(id=key,source=base+sources[src],file=sources[src],title=title,text=answer))
add('D01','S','Tách tập theo người viết','Dữ liệu UCI gồm 3.823 ảnh huấn luyện của 30 người và 1.797 ảnh kiểm tra của 13 người khác. Hai tập không trùng người viết.')
add('D02','S','Giới hạn của phép chia cũ','Điểm 354/360 của bản cũ đến từ chia ngẫu nhiên 1.797 ảnh trong scikit-learn. Khi đổi sang cách tách người viết, cả kích thước và thành phần tập huấn luyện đều thay đổi. Không thể quy toàn bộ chênh lệch cho người viết.')
add('D03','B','Đầu vào và chuẩn hóa pixel','Ảnh 8 × 8 có 64 giá trị trong khoảng 0–16. Chia từng giá trị cho 16 để đưa về khoảng 0–1. Mô hình giữ cả 64 đặc trưng.')
add('D04','S','Kiểm tra trùng lặp dữ liệu','Kiểm tra các vector pixel cho thấy không có ảnh giống hệt giữa tập huấn luyện và tập kiểm tra. Danh tính người viết được tách theo tài liệu UCI.')
add('D05','T','Bản đồ 3D và rò rỉ dữ liệu','t-SNE chiếu 64 đặc trưng của 1.797 ảnh kiểm tra xuống 3 chiều để minh họa. Mô hình phân loại không dùng tọa độ 3D. Vị trí điểm cố định theo ảnh gốc.')
add('D06','T','Thông số t-SNE','Bản đồ 3D dùng t-SNE với perplexity 35, khởi tạo PCA, tốc độ học tự động, tối đa 1.000 vòng lặp và seed 42. Khoảng cách giữa các cụm xa nhau không có đơn vị vật lý.')
add('D07','S','Tăng cường dữ liệu huấn luyện','Mỗi ảnh huấn luyện được giữ nguyên và bổ sung bốn bản dịch một pixel trái, phải, lên, xuống. Số vector lưu tăng từ 3.823 lên 19.115, gấp 5 lần. Không thêm ảnh kiểm tra vào tập học.')
add('D08','S','Dịch chéo và mất nét','Khi dịch ảnh, phần tràn bị cắt và ô trống được điền 0. Dịch chéo một pixel trên cả hai trục đi xa √2 pixel, nên tác động của hướng, độ dịch và mất nét bị trộn lẫn.')
add('D09','S','Giới hạn thống kê','Mỗi nhóm bốn hướng tạo 7.188 lượt thử từ cùng 1.797 ảnh. Các biến thể và ảnh của cùng người viết có tương quan. Kết quả chỉ mô tả bộ dữ liệu này, không có khoảng tin cậy theo người viết.')
add('D10','S','Macro-F1 và trung bình theo lớp','Macro-F1 lấy trung bình F1 của 10 lớp với trọng số bằng nhau. Với phép dịch, điểm được tính gộp trên bốn hướng trong từng nhóm.')
add('D11','B','Thiết lập mô hình đối chứng','Hồi quy logistic dùng L2 với alpha 1. SVM dùng kernel RBF với C = 1 và gamma = scale. Hai mô hình 5-NN dùng khoảng cách Euclid, bỏ phiếu đồng đều với k = 5.')
import sys,hashlib
raw=pathlib.Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != '6c4e38498c686745c0a135aac674cb07ae1482cbecfe07b5126acd4db14104a8': raise ValueError('Unexpected metrics file')
metrics=json.loads(raw)
def pct(x):return f'{100*x:.2f}%'.replace('.',',')
for key,name,m in [('K','5-NN gốc','knn'),('A','5-NN tăng cường','augmented'),('S','SVM RBF','svm'),('R','Hồi quy logistic','logreg'),('C','Lớp phổ biến nhất (majority)','majority')]:
 for i,(label,col,n) in enumerate([('ảnh gốc','clean','1.797'),('dịch ngang hoặc dọc','shifted','7.188'),('dịch chéo','diagonal','7.188')],1):
  q=metrics['models'][m][col]
  add(f'{key}0{i}','M',name+' · '+label, f'{name} trên {label} đạt độ chính xác {pct(q["accuracy"])}, đúng {q["correct"]:,}/{n} lượt. Macro-F1 là {q["macro_f1"]:.4f}.'.replace(f'{q["correct"]:,}',f'{q["correct"]:,}'.replace(',','.')).replace('là 0.','là 0,'))
for i,(label,col) in enumerate([('ảnh gốc','clean'),('dịch ngang hoặc dọc','shifted'),('dịch chéo','diagonal')],1):
 v=metrics['paired'][col]
 add(f'P0{i}','S','Đánh đổi trên '+label, f'So với 5-NN gốc trên {label}, tăng cường sửa {v["fixed"]:,} lỗi nhưng tạo {v["broken"]} lỗi mới. Độ chính xác tăng {v["delta_pp"]:.2f} điểm phần trăm.'.replace(f'{v["fixed"]:,}',f'{v["fixed"]:,}'.replace(',','.')).replace(f'{v["delta_pp"]:.2f}',f'{v["delta_pp"]:.2f}'.replace('.',',')))
add('P04','S','Mẫu 18 · lỗi được sửa','Mẫu 18 có nhãn 8. Dịch trái khiến 5-NN gốc đoán 5, bản tăng cường đoán đúng 8. Dịch chéo lên trái khiến cả hai cùng đoán 5.')
add('P05','S','Mẫu 134 · lỗi mới','Mẫu 134 là chữ số 4. Trên ảnh gốc, 5-NN cơ sở đọc đúng 4 nhưng phiên bản tăng cường đoán nhầm thành 1.')
add('P06','S','Độ bao phủ lớp 8 khi dịch chéo','Trên ảnh dịch chéo, 5-NN tăng cường nhận ra 286/696 lượt của chữ số 8. Recall lớp 8 chỉ đạt 41,09%, dù độ chính xác chung đạt 76,29%.')
add('P07','S','Giới hạn so sánh thuật toán','Chỉ 5-NN được thử với dữ liệu tăng cường. Kết quả chưa chứng minh họ mô hình nào tốt nhất nếu mọi mô hình đều được tăng cường hay tinh chỉnh siêu tham số.')
add('P08','S','Ma trận nhầm lẫn và chỉ số hàng','Ma trận nhầm lẫn có hàng là nhãn thật, cột là dự đoán, theo thứ tự 0–9. Dòng test_id trong CSV đánh số từ 0 theo tập kiểm tra UCI.')
add('G01','G','Hàm mất mát và điểm khởi đầu','Gradient Lab dùng L(x,y) = (x² + 9y²)/2, gradient (x, 9y). Điểm khởi đầu là (−3,7; 1,25), vận tốc ban đầu bằng 0, mất mát ban đầu là 13,87625.')
add('G02','G','Điều kiện hội tụ của Gradient Descent','Với hàm bậc hai của Gradient Lab, Gradient Descent hội tụ khi 0 < η < 2/9. Mỗi bước nhân x với 1−η và y với 1−9η. Ở biên 2/9, y đổi dấu nhưng không nhỏ đi.')
add('G03','G','Tốc độ học quá lớn','Khi η = 0,25, hệ số của y là −1,25. Trị tuyệt đối tăng 1,25 lần mỗi bước, khiến Gradient Descent phân kỳ trên hàm này.')
add('G04','G','Vì sao Momentum ổn định','Tại η = 0,25 và β = 0,63, hai nghiệm đặc trưng trên mỗi trục là một cặp phức liên hợp có độ lớn √0,63 xấp xỉ 0,794. Độ lớn dưới 1 nên dao động tắt dần.')
add('G05','L','Cập nhật trọng số và động lượng','Momentum tính v mới bằng β nhân v cũ cộng gradient, sau đó trừ η nhân v mới khỏi trọng số. Khi β = 0, quy tắc trở thành Gradient Descent.')
add('G06','G','Giới hạn đồ thị tối ưu','Đồ thị hiển thị mất mát theo thang logarit với sàn 10⁻⁶ và tự điều chỉnh tỷ lệ bề mặt. Ngưỡng hội tụ chỉ áp dụng cho hàm và quy tắc cập nhật đang xét, không dùng chung cho mọi mạng nơ-ron.')
for i,(eta,gd,m) in enumerate([('0,12','6,889 × 10⁻⁴','4,934 × 10⁻⁷'),('0,21','1,597 × 10⁻³','9,141 × 10⁻⁷'),('0,25','6,677 × 10⁷','1,340 × 10⁻⁶')],7):
 add(f'G0{i}','G','Mất mát sau 36 bước · η = '+eta, f'Sau 36 bước với tốc độ học η = {eta}, Gradient Descent có mất mát {gd}, còn Momentum với β = 0,63 đạt {m}.')
(p/'docs/corpus.json').write_text(json.dumps(docs,ensure_ascii=False,indent=2)+'\n')
print(len(docs))
