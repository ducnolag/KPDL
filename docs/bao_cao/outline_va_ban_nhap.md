Mở đầu
	1. Đặt vấn đề 
    2. Cơ sở hình thành đề tài	
    3. Mục tiêu đề tài
    4. Đối tượng và phương pháp nghiên cứu
    5. Ý nghĩa thực tiễn
Nội dung
	Chương 1: Cơ sở lý thuyết
        1.1. Khái quát về khai phá dữ liệu
        1.2. Học có giám sát và Bài toán hồi quy 
        1.3 Hồi quy tuyến tính (Linear Regression)
        1.4. Phương pháp học dựa trên cây quyết định (Tree-based Methods)  
        1.5. XGBoost
        1.6. Các chỉ số đánh giá mô hình hồi quy
    Chưởng 2: Mô tả bộ dữ liệu
        2.1 nguồn dữ liệu thu thập
        2.2 quy mô cấu trúc dữ liệu
        2.3 mô tả chi tiết bộ dữ liệu
    Chương 3: Tiền xử lý dữ liệu (Nghiên cứu sau)
    Chương 4: Xây dựng và huấn luyện mô hình (có thể so sánh với các mô hình khác để thêm điểm sáng tạo và khác biệt, lý do xgboost tốt hơn)
        4.1. Xây dựng mô hình 
        4.2. Huấn luyện mô hình
        4.3. Đánh giá mô hình
        4.4. Tinh chỉnh tham số
    Chương 5: Kết quả thực nghiệm và đánh giá
    Chương 6: Thảo luận và đề xuất ứng dụng
Kết luận

1.1. Đặt vấn đề
Với phần lớn các gia đình, việc mua nhà là một trong những khoản chi lớn nhất trong đời. Số tiền bỏ ra thường bằng tích lũy của nhiều năm, và có thể là cộng thêm với một khoản vay dài hạn, nên chỉ cần mua đắt hơn giá trị thật vài phần trăm cũng đã là một thiệt hại đáng kể. Vì vậy, trước khi đặt cọc, người mua nào cũng muốn biết một điều: căn nhà này rao như vậy là đắt hay rẻ so với thị trường.
Ở thời điểm cuối năm 2026, câu hỏi đó có vẻ khó trả lời hơn trước. Sau hai năm 2024–2025 tăng giá rất nhanh, thị trường nhà ở Hà Nội đang có dấu hiệu chững lại. Theo số liệu của CBRE, trong quý III/2026 giá chào bán căn hộ sơ cấp trung bình toàn thị trường ở mức 86 triệu đồng/m², thấp hơn 9% so với quý trước. Giá căn hộ thứ cấp vào khoảng 60 triệu đồng/m², giảm 8% so với cùng kỳ năm 2025, và đây là lần đầu tiên chỉ số này giảm theo năm sau hai năm tăng nhanh [1]. Số căn hộ bán được trong quý chỉ hơn 3.900 căn, giảm 66% so với cùng kỳ, trong lúc lãi suất thả nổi ở một số ngân hàng đã lên 13–15%/năm [1]. Giá giảm nhưng mặt bằng vẫn rất cao so với thu nhập: một nghiên cứu công bố năm 2026 dẫn số liệu của Numbeo cho thấy tỷ lệ giá nhà trên thu nhập hộ gia đình ở Việt Nam là 30,2, nghĩa là một hộ phải dành toàn bộ thu nhập trong hơn 30 năm mới mua được một căn nhà [2].
Ngay cả số liệu của các đơn vị nghiên cứu chuyên nghiệp cũng không thống nhất. Cùng quý III/2026 và cùng thị trường Hà Nội, Savills công bố giá căn hộ sơ cấp trung bình là 107 triệu đồng/m² và thứ cấp là 75 triệu đồng/m² [2], cao hơn khoảng 25% so với con số của CBRE. Chênh lệch này nhiều khả năng đến từ phạm vi khảo sát và cách tính của từng đơn vị, nhưng nó cho thấy một thực tế: người mua bình thường không có một mức giá tham chiếu chung nào để dựa vào.
Với nhà thổ cư, việc định giá còn khó hơn căn hộ. Khảo sát của báo VnBusiness tháng 3/2026 ghi nhận giá rao nhà thổ cư ở nhiều khu vực Hà Nội đã tăng 20–40% chỉ sau một năm. Có những căn diện tích hơn 30 m² ở khu vực Thái Thịnh, Trường Chinh được rao 9,5–9,6 tỷ đồng, tương đương khoảng 280–300 triệu đồng/m² [3]. Các căn hộ trong cùng một tòa nhà còn có thể so sánh với nhau, còn hai căn nhà trong ngõ thì gần như không bao giờ giống nhau. Mỗi căn khác nhau về diện tích, mặt tiền, độ rộng ngõ, số tầng và giấy tờ pháp lý, nên không thể lấy giá của căn bên cạnh rồi áp sang.
Nguồn thông tin mà người mua tiếp cận được chủ yếu là giá rao trên các trang tin và lời tư vấn của môi giới, mà cả hai đều chưa đủ tin cậy. Báo cáo giám sát chuyên đề của Ban Đô thị, HĐND thành phố Hà Nội về thị trường bất động sản giai đoạn 1/2024–7/2026 nêu rõ tình trạng môi giới thao túng giá, gây nhiễu loạn thông tin. Bản thân các sở, ngành cũng thiếu dữ liệu về giá chuyển nhượng và giá bán thực, còn giá ghi trên hợp đồng công chứng thường thấp hơn nhiều so với giá thật [4]. Ở góc nhìn quốc tế, Chỉ số Minh bạch Bất động sản Toàn cầu 2026 của JLL xếp Việt Nam thứ 50/88, thuộc nhóm bán minh bạch. Theo báo cáo này, dữ liệu công khai chỉ chiếm khoảng 20% nguồn thông tin dùng để định giá tại Việt Nam, và độ chính xác định giá ước tính ở mức 60–75%, so với 85–95% ở các thị trường minh bạch cao [5].
Trong khi đó, mỗi ngày có một lượng lớn tin rao bán nhà được đăng công khai trên các trang như Nhà Tốt, Mogi hay Alonhadat. Mỗi tin thường ghi diện tích, vị trí, số tầng, số phòng, tình trạng pháp lý và giá mong muốn của người bán. Từng tin riêng lẻ có thể bị rao cao hơn mặt bằng chung vì người bán kỳ vọng nhiều, hoặc thấp hơn vì cần bán gấp. Nhưng khi gom hàng nghìn tin lại, những chênh lệch đó bù trừ cho nhau và để lộ ra mặt bằng giá rao của từng khu vực, từng loại nhà. Mặt bằng này vẫn là giá người bán mong muốn nên thường cao hơn giá giao dịch thật, nhưng nó đủ để biết một căn cụ thể đang được rao cao hay thấp so với những căn tương tự.
Từ đó, vấn đề mà đề tài đặt ra là: có thể dùng dữ liệu tin rao để xây dựng một mô hình ước lượng mức giá hợp lý của một căn nhà ở Hà Nội khi biết các đặc điểm của nó hay không. Nếu làm được, người dùng chỉ cần nhập thông số căn nhà là có ngay một khoảng giá tham khảo để so với giá đang được rao, thay vì phải dựa hoàn toàn vào cảm tính hoặc tin vào lời người bán.
1.2. Cơ sở hình thành đề tài
Đề tài được hình thành trên hai cơ sở: nhu cầu thực tế của thị trường, nền tảng lý thuyết về định giá nhà ở.
1.2.1. Nhu cầu thực tế
Đề tài được hình thành dựa trên nhu cầu cần có một công cụ tham chiếu giá đến từ cả hai phía. Người mua cần biết mình có đang trả quá cao hay không. Người bán cũng cần một mức giá hợp lý để rao, vì trong giai đoạn thanh khoản thấp như hiện nay, những căn bị đẩy giá quá cao sẽ nằm lại trên thị trường rất lâu [3].
Về chính sách, Nhà nước đang đi theo hướng minh bạch hóa dữ liệu. Nghị định 357/2025/NĐ-CP đặt nền tảng pháp lý cho việc cấp mã định danh điện tử cho từng bất động sản, triển khai từ ngày 1/3/2026 [6]. Tuy nhiên, từ lúc có mã định danh đến lúc người dân tra cứu được giá giao dịch thật của từng khu vực vẫn cần thêm thời gian. Chính vì thế, giá rao trên mạng gần như là nguồn dữ liệu duy nhất mà ai cũng tiếp cận được, nên việc khai thác nguồn này một cách có hệ thống là cần thiết.
Một thay đổi khác cũng ảnh hưởng trực tiếp đến việc tra cứu giá. Từ ngày 1/7/2025, Hà Nội bỏ cấp quận, huyện và sắp xếp lại còn 126 xã, phường. Trên các trang tin hiện nay, có tin ghi địa chỉ theo tên phường cũ, có tin ghi theo tên mới, khiến việc so sánh giá giữa các khu vực càng rối. Vì thế, muốn so sánh được thì phải chuẩn hóa địa chỉ về cùng một quy ước, việc mà một người mua đơn lẻ khó tự làm.
1.2.2. Nền tảng lý thuyết
Về mặt lý thuyết, đề tài dựa trên mô hình định giá hưởng thụ do Nhà kinh tế học lao động người Mỹ Sherwin Rosen đề xuất năm 1974 [7]. Theo mô hình này, giá một căn nhà không phải là một con số ngẫu nhiên mà là tổng giá trị của các đặc điểm tạo nên nó, như diện tích, vị trí, số tầng hay tình trạng pháp lý. Nếu có đủ dữ liệu về nhiều căn nhà, ta có thể ước lượng được thị trường trả bao nhiêu cho từng đặc điểm.
Cách làm truyền thống là dùng hồi quy tuyến tính. Cách này dễ giải thích nhưng khó mô tả được những quan hệ phức tạp trong giá nhà. Chẳng hạn, thêm một mét mặt tiền ở nhà mặt phố có giá trị khác hẳn thêm một mét mặt tiền ở nhà trong ngõ. Các mô hình dựa trên cây quyết định có thể xử lý tốt hơn những trường hợp như vậy. Vì thế, với đề tài này nhóm đã lựa chọn XGBoost, thuật toán tăng cường gradient do Chen và Guestrin công bố năm 2016 [8]. Thuật toán này được nhóm lựa chọn không chỉ giải quyết tốt các trường hợp như đã phân tích ở trên mà cũng là vì hai lý do: Thứ nhất, thuật toán này đã được dùng rộng rãi và cho kết quả tốt trên dữ liệu dạng bảng; Thứ hai, nó tự xử lý được các ô trống, điều rất quan trọng vì tin rao hiếm khi điền đầy đủ mọi thông tin.
1.3. Mục tiêu đề tài
1.3.1. Mục tiêu tổng quát
Mục tiêu của đề tài là xây dựng một mô hình dựa trên thuật toán XGBoost để ước lượng mức giá rao hợp lý của nhà ở tại Hà Nội từ các đặc điểm của căn nhà, sử dụng dữ liệu tin rao bán thu thập từ các trang bất động sản trực tuyến. Về bản chất, đây là bài toán hồi quy có giám sát: đầu vào là các đặc điểm của căn nhà, đầu ra là giá rao, một giá trị số liên tục. Từ mức giá ước lượng này, mô hình cung cấp một khoảng giá tham khảo để người mua và người bán đối chiếu với giá đang được rao, thay vì chỉ dựa vào cảm tính hoặc lời tư vấn của môi giới.
Dữ liệu của đề tài là giá rao tại một thời điểm, nên kết quả của mô hình là mức giá rao hợp lý của căn nhà ở thời điểm hiện tại, không phải giá giao dịch cuối cùng và cũng không phải dự báo xu hướng giá trong tương lai.
1.3.2. Mục tiêu cụ thể
Khi hoàn thành, đề tài hướng tới bốn kết quả chính sau:
Một mô hình XGBoost ước lượng được giá rao nhà ở Hà Nội. Mô hình được huấn luyện và tinh chỉnh trên bộ dữ liệu thu thập từ Nhà Tốt, Mogi và Alonhadat, nhận vào các đặc điểm của căn nhà và trả về mức giá rao ước lượng.
Đánh giá được độ chính xác của mô hình và khoảng giá tham khảo. Tìm ra mức sai số của mô hình được đo trên tập dữ liệu, từ đó nhóm dựng khoảng giá quanh mức giá ước lượng và xét xem khoảng giá này có đủ hẹp để người mua dùng làm mức tham chiếu hay không.
Chỉ ra các đặc điểm ảnh hưởng nhiều nhất đến giá nhà: Mô hình cho biết vị trí, diện tích, số tầng hay tình trạng pháp lý tác động đến giá nhiều hay ít, đối chiếu với mô hình định giá hưởng thụ ở mục 1.2.2.
Rút ra kết luận về khả năng ứng dụng và giới hạn của mô hình. Nhóm nêu mô hình có thể dùng làm công cụ tra cứu khoảng giá tham khảo, không dùng để dự báo giá tương lai hay coi kết quả là giá giao dịch thật, và đề xuất hướng phát triển tiếp theo.
1.4. Đối tượng, phạm vi và phương pháp nghiên cứu
Đối tượng nghiên cứu: Bộ dữ liệu thực tế gồm 5.006 bản ghi tin đăng rao bán nhà ở với 32 thuộc tính, được thu thập tự động từ 3 sàn giao dịch BĐS trực tuyến lớn tại Việt Nam gồm:
Nhà Tốt - Chợ Tốt (nhatot): 3.175 bản ghi (chiếm 63.42%).
Mogi (mogi): 1.305 bản ghi (chiếm 26.07%).
Alonhadat (alonhadat): 526 bản ghi (chiếm 10.51%).
Phạm vi nghiên cứu: Tập trung vào các loại hình nhà ở đang được rao bán (gồm nhà riêng, chung cư, biệt thự, liền kề, shophouse) trên địa bàn 29 quận, huyện, thị xã của thành phố Hà Nội. 
Phương pháp nghiên cứu: Phương pháp thu thập, tích hợp dữ liệu đa nguồn, tiền xử lý dữ liệu đối với các trường dữ liệu khuyết thiếu và phương pháp mô hình hóa trọng tâm với XGBoost và đối sánh thực nghiệm.
1.5. Ý nghĩa thực tiễn 
Ý nghĩa bài toán
Trong quy trình khám phá tri thức từ dữ liệu (KDD) [9], bài toán của đề tài nằm ở bước khai phá dữ liệu với chức năng chính là hồi quy dự đoán (ước lượng giá trị số liên tục của giá rao bán từ các đặc điểm đầu vào), đi kèm chức năng mô tả, giải thích thông qua việc đo lường mức độ quan trọng của từng thuộc tính tác động đến giá nhà. Về mặt khoa học, đề tài kiểm chứng và đối sánh hiệu quả thực tế giữa mô hình tuyến tính cổ điển (Hồi quy tuyến tính), mô hình phân nhánh đơn lẻ (Cây quyết định) và thuật toán tăng cường độ dốc (XGBoost) trên bộ dữ liệu bất động sản đa nguồn có tính phi tuyến tính cao và khuyết thiếu nhiều thuộc tính. Về mặt thực tiễn, đề tài chuyển hóa hàng nghìn tin rao bán rời rạc, nhiễu loạn trên mạng thành một công cụ tham chiếu giá có cơ sở dữ liệu rõ ràng, góp phần giảm tình trạng thiếu minh bạch thông tin trên thị trường nhà ở Hà Nội.
Đối tượng thụ hưởng trên thị trường:
Người mua nhà ở thực và Nhà đầu tư cá nhân
Ngân hàng và các tổ chức Tín dụng
Các nền tảng giao dịch bất động sản trực tuyến (nhatot, mogi, alonhadat)
Chuyên viên môi giới và đơn vị tư vấn bất động sản
2.1. Khái quát về khai phá dữ liệu
2.1.1. Khái niệm khai phá dữ liệu
Năm 1996, Fayyad, Piatetsky-Shapiro và Smyth phân biệt hai khái niệm hay bị dùng lẫn với nhau. Khám phá tri thức trong cơ sở dữ liệu (Knowledge Discovery in Databases, KDD) là toàn bộ quá trình tìm ra những mẫu hợp lệ, mới, có khả năng hữu ích và hiểu được từ dữ liệu. Khai phá dữ liệu (data mining) chỉ là một bước trong quá trình đó: bước áp dụng thuật toán để rút ra mẫu hoặc mô hình từ dữ liệu đã được chuẩn bị [9]. Trong giáo trình xuất bản năm 2012, Han, Kamber và Pei dùng nghĩa rộng hơn, gọi cả quá trình là khai phá dữ liệu vì cách gọi này phổ biến hơn trong thực tế [10]. Báo cáo dùng nghĩa rộng của Han và cộng sự, nhưng giữ cách chia bước của KDD để mô tả công việc của nhóm.
Theo Han và cộng sự, quá trình KDD gồm bảy bước [10]:
Làm sạch dữ liệu: loại bỏ nhiễu và dữ liệu không nhất quán.
Tích hợp dữ liệu: gộp dữ liệu từ nhiều nguồn.
Lựa chọn dữ liệu: lấy ra phần dữ liệu liên quan đến nhiệm vụ phân tích.
Biến đổi dữ liệu: đưa dữ liệu về dạng thuật toán dùng được, ví dụ tổng hợp hoặc chuẩn hóa.
Khai phá dữ liệu: áp dụng thuật toán để rút ra mẫu.
Đánh giá mẫu: dùng các độ đo để giữ lại những mẫu thật sự có ích.
Biểu diễn tri thức: trình bày kết quả cho người dùng.
Hình 2.1 minh họa quá trình này, trong đó bước lựa chọn và biến đổi dữ liệu được gộp chung, bước đánh giá mẫu và biểu diễn tri thức cũng vậy. Các mũi tên quay ngược cho thấy quá trình có thể lặp lại: kết quả đánh giá chưa đạt thì quay về chọn lọc, biến đổi lại dữ liệu.

Hình 2.1. Quá trình khám phá tri thức trong cơ sở dữ liệu (KDD)
Bốn bước đầu đều là chuẩn bị dữ liệu, và với đề tài này đây là phần tốn công nhất. Dữ liệu đến từ ba trang Nhà Tốt, Mogi và Alonhadat, mỗi trang ghi thông tin theo một kiểu, nên muốn tích hợp được thì phải thống nhất quy ước cho từng trường trước khi gộp
2.1.2. Quy trình CRISP-DM
KDD mô tả các bước xử lý dữ liệu, còn CRISP-DM (Cross-Industry Standard Process for Data Mining) mô tả cách tổ chức một dự án khai phá dữ liệu, từ lúc đặt câu hỏi đến lúc đưa kết quả vào sử dụng. Bản hướng dẫn CRISP-DM 1.0 công bố năm 2000 chia dự án thành sáu giai đoạn [11]. Bảng 2.1 đối chiếu từng giai đoạn với phần việc tương ứng trong đề tài.
Bảng 2.1. Các giai đoạn CRISP-DM và phần việc tương ứng trong đề tài
Giai đoạn
Nội dung chính
Trong đề tài
1. Hiểu nghiệp vụ (Business Understanding)
Xác định mục tiêu và tiêu chí thành công
Chương 1: ước lượng giá rao hợp lý của nhà ở Hà Nội từ đặc điểm căn nhà
2. Hiểu dữ liệu (Data Understanding)
Thu thập, mô tả, khám phá, kiểm tra chất lượng dữ liệu
Chương 3: 5.006 tin rao, 32 trường, ba nguồn
3. Chuẩn bị dữ liệu (Data Preparation)
Chọn, làm sạch, tạo thuộc tính, tích hợp, định dạng dữ liệu
Chương 4
4. Mô hình hóa (Modeling)
Chọn kỹ thuật, xây dựng mô hình, điều chỉnh tham số
Chương 5: XGBoost
5. Đánh giá (Evaluation)
Xét kết quả có đạt mục tiêu nghiệp vụ hay không
Mục 5.3 và Chương 6
6. Triển khai (Deployment)
Đưa mô hình vào sử dụng
Chương 7


CRISP-DM có hai đặc điểm ảnh hưởng tới cách nhóm làm. Thứ nhất, các giai đoạn không đi theo một chiều: chuẩn bị dữ liệu và mô hình hóa thường lặp lại nhiều vòng, vì mỗi kỹ thuật cần dữ liệu ở một dạng khác nhau [11]. Thứ hai, giai đoạn đánh giá đối chiếu kết quả với mục tiêu đặt ra ở giai đoạn 1, ngoài việc xem các chỉ số sai số. Với đề tài này, câu hỏi ở giai đoạn đánh giá là khoảng giá mô hình đưa ra có đủ hẹp để người mua dùng làm mức tham chiếu hay không.
2.1.3. Các dạng bài toán khai phá dữ liệu và vị trí của đề tài
Han và cộng sự chia các nhiệm vụ khai phá dữ liệu thành hai nhóm [10]. Nhóm mô tả (descriptive) tìm đặc điểm chung của dữ liệu hiện có, gồm phân cụm và khai phá luật kết hợp. Nhóm dự đoán (predictive) dùng dữ liệu đã biết để suy ra giá trị chưa biết, gồm phân lớp và hồi quy. Phân lớp và hồi quy đều học từ dữ liệu đã có nhãn (học có giám sát) và chỉ khác nhau ở biến đầu ra: phân lớp dự đoán nhãn rời rạc, còn hồi quy dự đoán giá trị số liên tục.
Bảng 2.2. Các dạng bài toán khai phá dữ liệu, minh họa bằng dữ liệu nhà ở
Dạng bài toán
Nhóm
Đầu ra
Ví dụ với dữ liệu tin rao nhà
Phân lớp
Dự đoán
Nhãn rời rạc
Xác định tin rao thuộc loại nhà riêng, chung cư hay biệt thự
Hồi quy
Dự đoán
Giá trị số liên tục
Ước lượng giá rao của một căn nhà (tỷ đồng)
Phân cụm
Mô tả
Các nhóm đối tượng tương tự, không cần nhãn
Gom các phường có mặt bằng giá gần nhau
Luật kết hợp
Mô tả
Các đặc điểm hay đi cùng nhau
Tìm những đặc điểm thường xuất hiện cùng nhau trong tin rao


Biến cần dự đoán của đề tài là giá rao, một giá trị số liên tục, và gần như mọi tin rao trong bộ dữ liệu đều có giá. Vì vậy đề tài thuộc nhóm bài toán dự đoán, cụ thể là hồi quy có giám sát. Đầu vào là các đặc điểm của căn nhà như diện tích, số tầng, mặt tiền, vị trí, loại hình và tình trạng pháp lý; đầu ra là mức giá rao ước lượng.
Đề tài có thể chuyển thành bài toán phân lớp bằng cách chia giá thành các khoảng như rẻ, trung bình, đắt, nhưng cách này làm mất thông tin: hai căn giá 4,1 tỷ và 5,9 tỷ có thể rơi vào cùng một khoảng, và một khoảng rộng gần 2 tỷ thì quá thô để làm tham chiếu. Hồi quy cho ra một mức giá ước lượng cụ thể, từ đó có thể dựng khoảng giá tham khảo dựa trên sai số của mô hình, nên nhóm giữ bài toán ở dạng hồi quy.
2.2. Học có giám sát và bài toán hồi quy
2.2.1. Phát biểu bài toán
Học có giám sát dùng một tập dữ liệu đã có sẵn đáp án D = {(Xi, Yi)}, i = 1, …, n để học quy luật đi từ đầu vào đến đầu ra [12, mục 2.1]. Trong đề tài, mỗi tin rao là một quan sát: Xi là vectơ các đặc điểm của căn nhà đã nêu ở mục 2.1.3, còn Yi là giá rao. Bài toán giả định giữa đặc điểm và giá có một quan hệ f chưa biết:
        (2.1)
U là sai số ngẫu nhiên có kỳ vọng bằng 0, gồm những gì dữ liệu không ghi lại được, ví dụ nội thất hay việc người bán đang cần tiền gấp. Thuật toán dùng D để tìm hàm ước lượng f̂, rồi dự đoán giá căn nhà mới bằng Ŷ = f̂(X). Phần sai lệch do U gây ra thì mô hình tốt đến đâu cũng không giảm được [12, mục 2.1]. Với giá rao, phần này khá lớn vì giá do người bán tự đặt, nên đề tài đưa ra một khoảng giá tham khảo quanh mức dự đoán.
2.2.2. Hàm mất mát và hàm hồi quy
Bài toán là hồi quy khi Y là số thực. Muốn so sánh các f̂ với nhau thì cần một hàm mất mát, hay dùng nhất là bình phương sai số (Y − Ŷ)2. Với hàm này, dự đoán tốt nhất cho một tổ hợp đặc điểm x là kỳ vọng có điều kiện [13, mục 2.4]:
        (2.2)
Hiểu đơn giản, đó là giá trung bình của các căn có cùng đặc điểm. "Mức giá rao hợp lý" ở mục 1.3 được hiểu theo nghĩa này. Vì không biết phân phối thật của dữ liệu, thuật toán chọn f̂ sao cho sai số bình phương trung bình trên tập huấn luyện nhỏ nhất:
        (2.3)
Các thuật toán khác nhau ở dạng hàm mà f̂ được phép có. Hồi quy tuyến tính chỉ dùng hàm tuyến tính (mục 2.3). Cây quyết định chia dữ liệu thành các vùng và lấy giá trung bình của từng vùng (mục 2.4). XGBoost cộng dồn kết quả của nhiều cây (mục 2.5). Dạng hàm càng linh hoạt thì mô tả được quan hệ càng phức tạp, nhưng cũng càng khó giải thích.
2.2.3. Quá khớp và thiếu khớp
Sai số nhỏ trên tập huấn luyện chưa chắc đã dự đoán tốt cho căn nhà mới. Mô hình quá linh hoạt có thể học thuộc cả nhiễu U, gọi là quá khớp (overfitting). Ví dụ, một cây quyết định đủ sâu có thể dành cho mỗi tin rao một lá riêng: sai số huấn luyện gần bằng 0, nhưng gặp căn mới thì đoán sai. Mô hình quá đơn giản lại bỏ sót những quan hệ có thật, gọi là thiếu khớp (underfitting), chẳng hạn dùng một đường thẳng cho quan hệ vốn cong giữa diện tích và giá. James và cộng sự gọi đây là sự đánh đổi giữa độ chệch và phương sai [12, mục 2.2.2].
Vì thế các chỉ số ở mục 2.6 phải được đo trên dữ liệu mà mô hình chưa thấy khi huấn luyện. Cách chia tập dữ liệu và tinh chỉnh tham số được trình bày ở Chương 5.

2.3. Hồi quy tuyến tính (Linear Regression)
2.3.1. Mô hình hồi quy tuyến tính bội
Hồi quy tuyến tính giả định f ở công thức (2.1) là hàm tuyến tính theo các tham số. Với k − 1 biến độc lập, hàm hồi quy tổng thể (PRF) có dạng:
        (2.4)
Trong đó β1 là hệ số chặn; βj (j = 2, …, k) là mức thay đổi trung bình của Y khi Xj tăng 1 đơn vị và các biến khác giữ nguyên; Ui là sai số ngẫu nhiên. Các hệ số được ước lượng từ mẫu, cho hàm hồi quy mẫu (SRF):
        (2.5)
Phần dư ei = Yi − Ŷi là ước lượng của Ui. Mô hình chỉ cần tuyến tính theo tham số, nên vẫn đưa được ln(diện tích) hay bình phương diện tích vào làm biến độc lập.
2.3.2. Ước lượng bằng phương pháp bình phương nhỏ nhất (OLS)
OLS chọn các β̂j sao cho tổng bình phương phần dư nhỏ nhất. Đây cũng là việc làm nhỏ nhất (2.3), chỉ khác là f̂ bị giới hạn trong các hàm tuyến tính:
        (2.6)
Viết dưới dạng ma trận Y = Xβ + U, trong đó X là ma trận n × k có cột đầu toàn số 1, nghiệm của bài toán là [14, chương 3]:
        (2.7)
Nghiệm chỉ tồn tại khi XTX khả nghịch, tức là không có biến nào là tổ hợp tuyến tính của các biến còn lại. Theo định lý Gauss–Markov, ước lượng OLS là ước lượng tuyến tính không chệch tốt nhất (BLUE) nếu thỏa mãn các giả thiết sau [14, chương 3]:
Quan hệ giữa Y và các biến độc lập là tuyến tính theo tham số;
Sai số có kỳ vọng bằng 0: E(Ui | X) = 0;
Phương sai sai số không đổi: Var(Ui) = σ2;
Các sai số không tương quan với nhau;
Không có đa cộng tuyến hoàn hảo giữa các biến độc lập.
Muốn dùng kiểm định t và F thì cần thêm giả thiết Ui có phân phối chuẩn. Với dữ liệu giá nhà, giả thiết 3 hay bị vi phạm vì căn càng đắt thì sai số càng lớn.
2.3.3. Diễn giải hệ số
Kiểm định t với giả thiết H0: βj = 0 cho biết biến Xj có ảnh hưởng đến giá hay không. Biến định tính như loại nhà hay pháp lý được đưa vào bằng biến giả. Thuộc tính có m nhóm thì cần m − 1 biến giả, nhóm còn lại làm nhóm cơ sở; nếu đưa đủ m biến cùng hệ số chặn sẽ gây đa cộng tuyến hoàn hảo (bẫy biến giả).
Khi biến phụ thuộc là ln(giá), hệ số được đọc theo phần trăm: Xj tăng 1 đơn vị thì giá thay đổi khoảng 100·βj%. Mỗi hệ số lúc này là mức giá thị trường trả thêm cho một đặc điểm, khớp với mô hình định giá hưởng thụ của Rosen ở mục 1.2.2 [7]. Nhờ vậy hồi quy tuyến tính trả lời trực tiếp mục tiêu 3 ở mục 1.3.2: mỗi đặc điểm làm giá tăng hay giảm bao nhiêu.
2.3.4. Hạn chế và vai trò trong đề tài
Với dữ liệu tin rao, hồi quy tuyến tính gặp ba hạn chế. Mô hình chỉ cộng dồn tác động của từng biến, nên tương tác giữa các biến (như ví dụ mặt tiền ở mục 1.2.2) phải tự tạo bằng tay. Vì dùng bình phương sai số, chỉ vài tin ghi sai giá đã đủ kéo lệch đường hồi quy. Ngoài ra OLS không chạy được khi dữ liệu có ô trống, mà tin rao thì hiếm khi điền đủ mọi trường. Cách xử lý ngoại lai và ô trống được trình bày ở Chương 4.
Trong đề tài, hồi quy tuyến tính là mô hình cơ sở để so sánh ở Chương 5. Nếu XGBoost không giảm được sai số rõ rệt so với mô hình này thì độ phức tạp thêm vào là không đáng.
2.6. Các chỉ số đánh giá 
Trong quy trình huấn luyện XGBoost, các chỉ số đánh giá không chỉ dùng để chấm điểm mô hình ở bước cuối cùng, mà còn đóng vai trò trực tiếp trong việc kiểm soát quá trình tạo cây (qua tham số eval_metric để kích hoạt dừng sớm khi sai số trên tập kiểm định không còn giảm) và tinh chỉnh siêu tham số. Đồng thời, chúng là thước đo chung để đối sánh hiệu năng giữa XGBoost với Hồi quy tuyến tính và Cây quyết định trên cùng tập dữ liệu nhà ở Hà Nội. 
- Sai số tuyệt đối trung bình (Mean Absolute Error – MAE)
MAE đo lường độ lớn trung bình của sai số giữa giá trị dự đoán và giá trị thực tế mà không xét đến dấu (âm hay dương):
Công thức:

MAE có cùng đơn vị đo với biến mục tiêu (tỷ VNĐ), giúp diễn giải trực quan mức chênh lệch trung bình theo tiền thật (ví dụ: MAE = 1,2 tỷ nghĩa là mô hình dự đoán lệch trung bình 1,2 tỷ đồng so với giá rao). Chỉ số này ít bị chi phối bởi một vài căn nhà có giá trị quá cao hoặc bất thường.
- Căn bậc hai sai số toàn phương trung bình (Root Mean Squared Error – RMSE)
RMSE là căn bậc hai của trung bình bình phương các sai số dự đoán:
Công thức: 

Do sai số (yi-yi) được bình phương trước khi lấy trung bình, RMSE sẽ lật tẩy toàn bộ những trường hợp mô hình dự đoán sai lệch lớn. Trong dữ liệu bất động sản Hà Nội - nơi tồn tại những căn nhà mặt phố hoặc biệt thự trị giá hàng chục đến hàng trăm tỷ đồng - việc kết hợp cả MAE và RMSE giúp đánh giá toàn diện mức độ ổn định của mô hình. Nếu RMSE lớn hơn nhiều so với MAE, điều đó cho thấy mô hình đang gặp sai số lớn ở phân khúc nhà giá trị cao.
- Sai số phần trăm tuyệt đối trung bình (Mean Absolute Percentage Error – MAPE)
MAPE biểu diễn sai số dự đoán dưới dạng tỷ lệ phần trăm so với giá trị thực tế:
Công thức: 

Trong định giá bất động sản, sai số tuyệt đối 500 triệu đồng đối với một căn hộ 2,5 tỷ (tương đương 20%) nghiêm trọng hơn rất nhiều so với sai số 500 triệu đồng ở một căn nhà mặt phố 50 tỷ (chỉ 1%). MAPE loại bỏ sự phụ thuộc vào quy mô giá trị căn nhà, cung cấp thước đo trực tiếp để nhóm dựng khoảng giá tham khảo (như đã đề cập ở Mục 1.3.2).
- Hệ số xác định (Coefficient of Determination – R2): R2 đo lường tỷ lệ phương sai của biến phụ thuộc (giá nhà) được giải thích bởi các biến độc lập đầu vào của mô hình:
Công thức: 

Giá trị của R2 thường nằm trong khoảng (-,1]. R2 càng tiến gần về 1 chứng tỏ tập các đặc trưng (vị trí, diện tích, số tầng, mặt tiền, pháp lý...) càng giải thích tốt sự biến thiên của giá nhà trên thị trường. Ngược lại, nếu R20, mô hình dự đoán còn kém hơn việc lấy giá trung bình của toàn bộ thị trường để làm kết quả ước lượng.








