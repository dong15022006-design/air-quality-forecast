let pmChartInstance = null;
let lineChartInstance = null;
let radarChartInstance = null;

// Chuyển đổi Tab
function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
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

        // Tính toán KPI
        const pmValues = data.points.map(p => p.predicted_pm25);
        const avgPm = pmValues.reduce((a, b) => a + b, 0) / pmValues.length;
        const sorted = [...data.points].sort((a, b) => b.predicted_pm25 - a.predicted_pm25);
        
        document.getElementById('stat-worst-station').innerText = sorted[0].station;
        document.getElementById('stat-worst-value').innerText = `${sorted[0].predicted_pm25.toFixed(1)} µg/m³`;
        document.getElementById('stat-avg-pm').innerText = `${avgPm.toFixed(1)} µg/m³`;
        document.getElementById('stat-best-station').innerText = sorted[sorted.length - 1].station;
        document.getElementById('stat-best-value').innerText = `${sorted[sorted.length - 1].predicted_pm25.toFixed(1)} µg/m³`;
        
        const now = new Date(data.generated_at);
        document.getElementById('stat-time').innerText = now.toLocaleTimeString('vi-VN');
        document.getElementById('stat-date').innerText = now.toLocaleDateString('vi-VN');

        // Render Biểu đồ
        renderBarChart(sorted);
        renderLineChart(data.points); // Line chart dùng dữ liệu gốc
        renderRadarChart(data.points);

        // Render Bảng
        renderTable(sorted);

    } catch (error) {
        tableContainer.innerHTML = `<div class="loading-state" style="color: var(--danger)">❌ Lỗi: ${error.message}</div>`;
    }
}

// 1. Biểu đồ Cột (Bar)
function renderBarChart(data) {
    const ctx = document.getElementById('pmChart').getContext('2d');
    if (pmChartInstance) pmChartInstance.destroy();

    const bgColors = data.map(d => d.predicted_pm25 <= 50 ? 'rgba(16, 185, 129, 0.7)' : (d.predicted_pm25 <= 100 ? 'rgba(245, 158, 11, 0.7)' : 'rgba(239, 68, 68, 0.7)'));

    pmChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.station),
            datasets: [{
                label: 'PM2.5 (µg/m³)',
                data: data.map(d => d.predicted_pm25),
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
                x: { grid: { display: false }, ticks: { color: '#94a3b8', maxRotation: 45 } }
            }
        }
    });
}

// 2. Biểu đồ Đường (Line Chart có đổ màu Area)
function renderLineChart(data) {
    const ctx = document.getElementById('lineChart').getContext('2d');
    if (lineChartInstance) lineChartInstance.destroy();

    // Sắp xếp theo bảng chữ cái để biểu đồ đường chạy mượt mà
    const sortedAlpha = [...data].sort((a, b) => a.station.localeCompare(b.station));

    // Gradient cho vùng đổ màu
    let gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(56, 189, 248, 0.5)');
    gradient.addColorStop(1, 'rgba(56, 189, 248, 0.0)');

    lineChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: sortedAlpha.map(d => d.station),
            datasets: [{
                label: 'PM2.5 (µg/m³)',
                data: sortedAlpha.map(d => d.predicted_pm25),
                borderColor: '#38bdf8',
                backgroundColor: gradient,
                borderWidth: 3,
                pointBackgroundColor: '#fff',
                pointBorderColor: '#38bdf8',
                pointBorderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 6,
                fill: true, // Đổ màu vùng dưới đường
                tension: 0.4 // Đường cong mềm mại
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#94a3b8' } },
                x: { grid: { display: false }, ticks: { color: '#94a3b8', maxRotation: 45 } }
            }
        }
    });
}

// 3. Biểu đồ Radar (Mạng nhện)
function renderRadarChart(data) {
    const ctx = document.getElementById('radarChart').getContext('2d');
    if (radarChartInstance) radarChartInstance.destroy();

    radarChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: data.map(d => d.station),
            datasets: [{
                label: 'Nồng độ PM2.5',
                data: data.map(d => d.predicted_pm25),
                backgroundColor: 'rgba(245, 158, 11, 0.3)', // Vàng trong suốt
                borderColor: '#f59e0b',
                pointBackgroundColor: '#fff',
                pointBorderColor: '#f59e0b',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: '#f59e0b',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                r: { // Trục của Radar
                    angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                    grid: { color: 'rgba(255, 255, 255, 0.1)' },
                    pointLabels: { color: '#f8fafc', font: { size: 12, weight: 'bold' } },
                    ticks: { display: false, beginAtZero: true }
                }
            }
        }
    });
}

function renderTable(data) {
    let html = `<table>
        <thead><tr><th>Trạm</th><th>Dự báo PM2.5</th><th>Trạng thái</th></tr></thead><tbody>`;
        
    data.forEach(point => {
        const pm = point.predicted_pm25;
        let badgeClass = "badge-good", label = "Tốt";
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