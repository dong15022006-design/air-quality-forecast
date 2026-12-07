async function fetchForecast() {
    const statusDiv = document.getElementById('status');
    const container = document.getElementById('result-container');
    
    statusDiv.innerHTML = `<span style="color: #f59e0b">Đang tải dữ liệu từ vệ tinh...</span>`;
    
    try {
        const response = await fetch('/api/v1/forecast');
        if (!response.ok) throw new Error("Lỗi kết nối API");
        
        const data = await response.json();
        statusDiv.innerHTML = `Cập nhật lần cuối: <strong>${new Date(data.generated_at).toLocaleString('vi-VN')}</strong>`;
        
        if (data.points.length === 0) {
            container.innerHTML = "<div class='loading-state'>Chưa có đủ dữ liệu để dự báo. Vui lòng đợi...</div>";
            return;
        }
        
        // Sắp xếp dữ liệu theo mức độ ô nhiễm giảm dần (cảnh báo trước)
        data.points.sort((a, b) => b.predicted_pm25 - a.predicted_pm25);

        let html = `<table>
            <thead>
                <tr>
                    <th>Trạm quan trắc</th>
                    <th>Thời gian dữ liệu</th>
                    <th>Dự báo PM2.5 (1h tới)</th>
                    <th>Đánh giá</th>
                </tr>
            </thead>
            <tbody>`;
            
        data.points.forEach(point => {
            const pm = point.predicted_pm25;
            let badgeClass = "pm-good";
            let badgeText = "Tốt";
            
            if (pm > 50 && pm <= 100) {
                badgeClass = "pm-moderate";
                badgeText = "Trung bình";
            } else if (pm > 100) {
                badgeClass = "pm-bad";
                badgeText = "Cảnh báo";
            }

            html += `<tr>
                <td><strong>${point.station}</strong></td>
                <td style="color: var(--text-muted)">${new Date(point.source_datetime).toLocaleString('vi-VN')}</td>
                <td><span class="pm-value ${badgeClass}">${pm.toFixed(2)} µg/m³</span></td>
                <td><span style="color: var(--text-muted); font-size: 13px">${badgeText}</span></td>
            </tr>`;
        });
        html += `</tbody></table>`;
        
        container.innerHTML = html;
    } catch (error) {
        statusDiv.innerHTML = `<span style="color: #ef4444">Lỗi kết nối máy chủ</span>`;
        container.innerHTML = `<div class="loading-state" style="color: #ef4444">❌ ${error.message}. Vui lòng thử lại sau.</div>`;
    }
}

window.onload = fetchForecast;