async function fetchForecast() {
    const statusDiv = document.getElementById('status');
    const container = document.getElementById('result-container');
    
    statusDiv.innerText = "Đang lấy dữ liệu mới nhất...";
    container.innerHTML = "";
    
    try {
        // Gọi API nội bộ
        const response = await fetch('/api/v1/forecast');
        
        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || "Lỗi kết nối API");
        }
        
        const data = await response.json();
        
        statusDiv.innerText = `Cập nhật thành công lúc: ${new Date(data.generated_at).toLocaleString('vi-VN')}`;
        
        if (data.points.length === 0) {
            container.innerHTML = "<p>Chưa có đủ dữ liệu để dự báo. Hãy đợi trạm quan trắc gửi dữ liệu.</p>";
            return;
        }
        
        // Tạo bảng HTML
        let html = `<table>
            <tr>
                <th>Trạm quan trắc</th>
                <th>Thời gian dữ liệu</th>
                <th>Dự báo PM2.5 (1h tới)</th>
            </tr>`;
            
        data.points.forEach(point => {
            html += `<tr>
                <td><strong>${point.station}</strong></td>
                <td>${new Date(point.source_datetime).toLocaleString('vi-VN')}</td>
                <td class="text-danger">${point.predicted_pm25.toFixed(2)} µg/m³</td>
            </tr>`;
        });
        html += `</table>`;
        
        container.innerHTML = html;
    } catch (error) {
        statusDiv.innerText = "❌ Lỗi: " + error.message;
        container.innerHTML = `<p style="color:red">Không thể lấy dữ liệu. Có thể API chưa được bật hoặc chưa nhận được dữ liệu từ trạm.</p>`;
    }
}

// Chạy tự động khi mở trang
window.onload = fetchForecast;