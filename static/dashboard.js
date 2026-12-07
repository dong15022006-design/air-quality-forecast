let pmChartInstance = null;
let doughnutChartInstance = null;

// Hàm chuyển đổi Tab
function switchTab(tabId) {
    // Ẩn tất cả tab content và xóa class active
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
    
    // Hiện tab được chọn
    document.getElementById(tabId).classList.add('active');
    event.target.classList.add('active');
}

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

        // 1. Tính toán KPI
        const pmValues = data.points.map(p => p.predicted_pm25);
        const avgPm = pmValues.reduce((a, b) => a + b, 0) / pmValues.length;
        const sorted = [...data.points].sort((a, b) => b.predicted_pm25 - a.predicted_pm25);
        const worst = sorted[0];
        const best = sorted[sorted.length - 1];

        // Cập nhật thẻ
        document.getElementById('stat-worst-station').innerText = worst.station;
        document.getElementById('stat-worst-value').innerText = `${worst.predicted_pm25.toFixed(1)} µg/m³`;
        document.getElementById('stat-avg-pm').innerText = `${avgPm.toFixed(1)} µg/m³`;
        document.getElementById('stat-best-station').innerText = best.station;
        document.getElementById('stat-best-value').innerText = `${best.predicted_pm25.toFixed(1)} µg/m³`;
        
        const now = new Date(data.generated_at);
        document.getElementById('stat-time').innerText = now.toLocaleTimeString('vi-VN');
        document.getElementById('stat-date').innerText = now.toLocaleDateString('vi-VN');

        // 2. Vẽ biểu đồ
        renderBarChart(sorted);
        renderDoughnutChart(sorted);

        // 3. Vẽ bảng
        renderTable(sorted);

    } catch (error) {
        tableContainer.innerHTML = `<div class="loading-state" style="color: var(--danger)">❌ Lỗi: ${error.message}</div>`;
    }
}

// Hàm vẽ Biểu đồ cột
function renderBarChart(data) {
    const ctx = document.getElementById('pmChart').getContext('2d');
    if (pmChartInstance) pmChartInstance.destroy();

    const labels = data.map(d => d.station);
    const values = data.map(d => d.predicted_pm25);
    const bgColors = values.map(v => {
        if (v <= 50) return 'rgba(16, 185, 129, 0.7)';
        if (v <= 100) return 'rgba(245, 158, 11, 0.7)';
        return 'rgba(239, 68, 68, 0.7)';
    });

    pmChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'PM2.5 (µg/m³)',
                data: values,
                backgroundColor: bgColors,
                borderColor: bgColors.map(c => c.replace('0.7', '1')),
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#94a3b8' } },
                x: { grid: { display: false }, ticks: { color: '#94a3b8', maxRotation: 45, minRotation: 45 } }
            }
        }
    });
}

// Hàm vẽ Biểu đồ tròn (Tỷ lệ)
function renderDoughnutChart(data) {
    const ctx = document.getElementById('doughnutChart').getContext('2d');
    if (doughnutChartInstance) doughnutChartInstance.destroy();

    // Đếm số lượng trạm theo mức độ
    let good = 0, moderate = 0, bad = 0;
    data.forEach(d => {
        if (d.predicted_pm25 <= 50) good++;
        else if (d.predicted_pm25 <= 100) moderate++;
        else bad++;
    });

    doughnutChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Tốt (0-50)', 'Trung bình (51-100)', 'Nguy hại (>100)'],
            datasets: [{
                data: [good, moderate, bad],
                backgroundColor: [
                    'rgba(16, 185, 129, 0.8)', 
                    'rgba(245, 158, 11, 0.8)', 
                    'rgba(239, 68, 68, 0.8)'
                ],
                borderColor: '#0f172a',
                borderWidth: 2,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#94a3b8', padding: 20, font: { size: 13 } }
                }
            },
            cutout: '65%' // Độ dày của vòng tròn
        }
    });
}

// Hàm render bảng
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