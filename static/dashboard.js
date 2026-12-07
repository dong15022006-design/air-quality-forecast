let pmChartInstance = null; // Biến lưu trữ biểu đồ để tránh vẽ đè

async function fetchForecast() {
    const tableContainer = document.getElementById('table-container');
    tableContainer.innerHTML = "<div class='loading-state'>Đang kết nối vệ tinh và xử lý dữ liệu...</div>";
    
    try {
        const response = await fetch('/api/v1/forecast');
        if (!response.ok) throw new Error("Không thể lấy dữ liệu từ API");
        
        const data = await response.json();
        
        if (data.points.length === 0) {
            tableContainer.innerHTML = "<div class='loading-state'>Chưa có dữ liệu dự báo.</div>";
            return;
        }

        // 1. Tính toán các chỉ số KPI
        const pmValues = data.points.map(p => p.predicted_pm25);
        const avgPm = pmValues.reduce((a, b) => a + b, 0) / pmValues.length;
        
        // Sắp xếp để tìm trạm cao nhất và thấp nhất
        const sorted = [...data.points].sort((a, b) => b.predicted_pm25 - a.predicted_pm25);
        const worst = sorted[0];
        const best = sorted[sorted.length - 1];

        // Cập nhật thẻ KPI
        document.getElementById('stat-worst-station').innerText = worst.station;
        document.getElementById('stat-worst-value').innerText = `${worst.predicted_pm25.toFixed(1)} µg/m³`;
        document.getElementById('stat-avg-pm').innerText = `${avgPm.toFixed(1)} µg/m³`;
        document.getElementById('stat-best-station').innerText = best.station;
        document.getElementById('stat-best-value').innerText = `${best.predicted_pm25.toFixed(1)} µg/m³`;
        
        const now = new Date(data.generated_at);
        document.getElementById('stat-time').innerText = now.toLocaleTimeString('vi-VN');
        document.getElementById('stat-date').innerText = now.toLocaleDateString('vi-VN');

        // 2. Vẽ biểu đồ (Chart.js)
        renderChart(sorted);

        // 3. Render Bảng
        renderTable(sorted);

    } catch (error) {
        tableContainer.innerHTML = `<div class="loading-state" style="color: var(--danger)">❌ Lỗi: ${error.message}</div>`;
    }
}

function renderChart(data) {
    const ctx = document.getElementById('pmChart').getContext('2d');
    
    // Nếu biểu đồ đã tồn tại, hủy nó trước khi vẽ mới
    if (pmChartInstance) pmChartInstance.destroy();

    // Lấy nhãn (Tên trạm) và dữ liệu (PM2.5)
    const labels = data.map(d => d.station);
    const values = data.map(d => d.predicted_pm25);

    // Tạo màu cho từng cột dựa trên mức độ ô nhiễm
    const bgColors = values.map(v => {
        if (v <= 50) return 'rgba(16, 185, 129, 0.7)'; // Xanh lá
        if (v <= 100) return 'rgba(245, 158, 11, 0.7)'; // Vàng
        return 'rgba(239, 68, 68, 0.7)'; // Đỏ
    });

    pmChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Nồng độ PM2.5 (µg/m³)',
                data: values,
                backgroundColor: bgColors,
                borderColor: bgColors.map(c => c.replace('0.7', '1')),
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    titleColor: '#fff',
                    bodyColor: '#fff',
                    borderColor: 'rgba(56, 189, 248, 0.5)',
                    borderWidth: 1,
                    padding: 10,
                    displayColors: false,
                    callbacks: {
                        label: function(context) { return context.raw.toFixed(2) + ' µg/m³'; }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8' }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', maxRotation: 45, minRotation: 45 }
                }
            }
        }
    });
}

function renderTable(data) {
    let html = `<table>
        <thead>
            <tr>
                <th>Trạm</th>
                <th>Dự báo PM2.5</th>
                <th>Trạng thái</th>
            </tr>
        </thead>
        <tbody>`;
        
    data.forEach(point => {
        const pm = point.predicted_pm25;
        let badgeClass = "badge-good";
        let label = "Tốt";
        
        if (pm > 50 && pm <= 100) { badgeClass = "badge-warning"; label = "Trung bình"; }
        else if (pm > 100) { badgeClass = "badge-danger"; label = "Nguy hại"; }

        html += `<tr>
            <td style="font-weight: 600; color: #fff;">${point.station}</td>
            <td><span class="pm-badge ${badgeClass}">${pm.toFixed(2)} µg/m³</span></td>
            <td style="color: var(--text-muted); font-size: 13px;">${label}</td>
        </tr>`;
    });
    html += `</tbody></table>`;
    
    document.getElementById('table-container').innerHTML = html;
}

window.onload = fetchForecast;