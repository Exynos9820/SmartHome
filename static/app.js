console.log("app.js version 3")
let temperatureChart;

async function refresh_chart() {
    const r = await fetch("/api/history");
    const result = await r.json();

    const xValues = [];
    const yValuesHum = [];
    const yValuesTemp = [];
    for (let i = 0; i < result.length; i++) {
        const entry = result[i];
        xValues.push(new Date(entry.timestamp * 1000).toLocaleString());
        yValuesTemp.push(entry.temperature);
        yValuesHum.push(entry.humidity);
    }

    if (temperatureChart) {
        temperatureChart.data.labels = xValues;
        temperatureChart.data.datasets[0].data = yValuesTemp;
        temperatureChart.data.datasets[1].data = yValuesHum;
        temperatureChart.update();
        return;
    }

    temperatureChart = new Chart(document.getElementById("chart"), {
        type: "line",
        data: {
            labels: xValues,
            datasets: [
            {
                backgroundColor:"rgba(255,0,0,1.0)",
                borderColor: "rgba(71, 71, 178, 0.1)",
                data: yValuesTemp,
                yAxisID: "yTemp",
                pointRadius: 1.5,

            },
            {
                backgroundColor:"rgba(0,0,255,1.0)",
                borderColor: "rgba(71, 71, 178, 0.1)",
                data: yValuesHum,
                yAxisID: "yHum",
                pointRadius: 1.5,

            },
            ]
        },
        options: {
            plugins: {
            legend: {display:false},
                title: {
                    display: true,
                    text: "Temperature by time",
                    font: {size:16}
                }
            },
             scales: {
                x: {
                    ticks: {
                    maxTicksLimit: 10,
                    autoSkip: true,
                    maxRotation: 0
                    }
                },
                yHum: {
                    position: "right",
                    title: { display: true, text: "Humidity (%)" },
                    ticks: { color: "rgb(50, 110, 220)" }
                },
                yTemp: {
                    position: "left",
                    title: { display: true, text: "Temperature (°C)" },
                    ticks: { color: "rgb(220, 60, 60)" },
                    grid: { drawOnChartArea: false }
                }
            }
        }
    });
}


async function refresh_sensor_data() {
    const r = await fetch("/api/last_data");
    const result = await r.json();
    const r2 = await fetch("/api/battery_prediction");
    const result2 = await r2.json();

    document.getElementById("curr_temp").textContent = "Temperature: " + result.temperature + "C";
    document.getElementById("curr_hum").textContent = "Humidity: " + result.humidity + "%";
    document.getElementById("curr_battery").textContent = "Battery: " + result.battery + "% Predicted to last: "
        + result2.prediction_days.toFixed(1) + " days";
}


async function refresh_raspberry_data() {
    const r = await fetch("/api/host_health");
    const result = await r.json();

    document.getElementById("curr_cpu").textContent = "Cpu: " + result.cpu_pct + "%"
    document.getElementById("curr_ram").textContent = "Available RAM: "
        + result.free_ram_gb.toFixed(1) + "/" + result.total_ram_gb.toFixed(1) + " GB"
    document.getElementById("curr_space").textContent = "Availble disk: "
        + result.free_disk_gb.toFixed(1) + "/" + result.total_disk_gb.toFixed(1) + " GB"
}


refresh_chart(); setInterval(refresh_chart, 180*1000);
refresh_sensor_data(); setInterval(refresh_sensor_data, 5000);
refresh_raspberry_data(); setInterval(refresh_raspberry_data, 5000);



