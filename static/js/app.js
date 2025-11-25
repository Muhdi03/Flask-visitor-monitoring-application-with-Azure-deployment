/**
 * Azure Monitor Dashboard - Client-Side JavaScript
 * =================================================
 * This script handles the interactive dashboard functionality including:
 * - Chart initialization and updates using Chart.js
 * - Real-time data fetching from the Flask API
 * - Statistics display and formatting
 * - Auto-refresh functionality
 */

// Global chart instances (initialized once and updated with new data)
let requestsChart = null;  // Hourly requests line chart
let dailyChart = null;      // Daily visitors bar chart

/**
 * Initialize Chart.js charts with configuration
 * Creates two charts: hourly requests (line) and daily visitors (bar)
 * Called once when the page loads
 */
function initCharts() {
    // Get canvas elements from the HTML and prepare 2D rendering context
    const requestsCtx = document.getElementById('requestsChart').getContext('2d');
    const dailyCtx = document.getElementById('dailyChart').getContext('2d');

    // Hourly Requests Chart - Line chart showing traffic by hour
    requestsChart = new Chart(requestsCtx, {
        type: 'line',  // Line chart for showing trends over time
        data: {
            labels: [],  // X-axis labels (hours), populated during updates
            datasets: [{
                label: 'Requests',
                data: [],  // Y-axis data (request counts), populated during updates
                borderColor: '#0078D4',  // Azure blue for the line
                backgroundColor: 'rgba(0, 120, 212, 0.1)',  // Light blue fill under the line
                borderWidth: 2,
                fill: true,  // Fill area under the line
                tension: 0.4,  // Curve smoothness (0 = straight lines, 1 = very curved)
                pointRadius: 0,  // Hide data points by default
                pointHoverRadius: 6  // Show larger points on hover
            }]
        },
        options: {
            responsive: true,  // Resize chart with container
            maintainAspectRatio: false,  // Allow custom height
            plugins: {
                legend: {
                    display: false  // Hide legend (only one dataset)
                },
                tooltip: {
                    mode: 'index',  // Show tooltip for all datasets at the same x-position
                    intersect: false,  // Show tooltip even if not directly over a point
                    backgroundColor: '#111',  // Dark background for tooltip
                    titleColor: '#fff',
                    bodyColor: '#B3B3B3',
                    borderColor: '#1F1F1F',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    grid: {
                        color: '#1F1F1F',  // Dark grid lines
                        drawBorder: false  // No border line
                    },
                    ticks: {
                        color: '#B3B3B3',  // Gray text for axis labels
                        font: {
                            size: 11
                        }
                    }
                },
                y: {
                    grid: {
                        color: '#1F1F1F',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#B3B3B3',
                        font: {
                            size: 11
                        }
                    },
                    beginAtZero: true  // Y-axis starts at 0
                }
            }
        }
    });

    // Daily Visitors Chart - Bar chart showing traffic by day
    dailyChart = new Chart(dailyCtx, {
        type: 'bar',  // Bar chart for comparing discrete time periods
        data: {
            labels: [],  // X-axis labels (dates)
            datasets: [{
                label: 'Daily Visitors',
                data: [],  // Y-axis data (visitor counts)
                backgroundColor: '#00BCF2',  // Light Azure blue for bars
                borderRadius: 6,  // Rounded corners on bars
                borderSkipped: false  // Apply border radius to all corners
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#111',
                    titleColor: '#fff',
                    bodyColor: '#B3B3B3',
                    borderColor: '#1F1F1F',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false  // No vertical grid lines for cleaner look
                    },
                    ticks: {
                        color: '#B3B3B3',
                        font: {
                            size: 11
                        }
                    }
                },
                y: {
                    grid: {
                        color: '#1F1F1F',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#B3B3B3',
                        font: {
                            size: 11
                        }
                    },
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Format a number with thousands separators
 * Examples: 1234 -> "1,234", 1000000 -> "1,000,000"
 * 
 * @param {number} num - The number to format
 * @returns {string} Formatted number string with commas
 */
function formatNumber(num) {
    // Regular expression: Insert comma before every group of 3 digits (from right)
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

/**
 * Update the statistics cards with new data
 * Updates the four main metric displays on the dashboard
 * 
 * @param {Object} data - Statistics object from the API containing:
 *   - total_visitors: Total all-time visitor count
 *   - today_visitors: Visitors today
 *   - week_visitors: Visitors in last 7 days
 *   - unique_visitors: Count of unique IP addresses
 */
function updateStats(data) {
    document.getElementById('totalVisitors').textContent = formatNumber(data.total_visitors);
    document.getElementById('todayVisitors').textContent = formatNumber(data.today_visitors);
    document.getElementById('weekVisitors').textContent = formatNumber(data.week_visitors);
    document.getElementById('uniqueVisitors').textContent = formatNumber(data.unique_visitors);
}

/**
 * Update both charts with new data from the API
 * Processes the raw data and updates Chart.js instances
 * 
 * @param {Object} data - Statistics object containing:
 *   - hourly_data: Array of [hour, count] tuples
 *   - daily_data: Array of [date, count] tuples
 */
function updateCharts(data) {
    // Update hourly requests chart
    // Create labels for all 24 hours (00:00 to 23:00)
    const hourlyLabels = Array.from({length: 24}, (_, i) => i.toString().padStart(2, '0') + ':00');
    const hourlyData = new Array(24).fill(0);  // Initialize with zeros
    
    // Fill in actual data from the API (only hours with visits will have non-zero values)
    data.hourly_data.forEach(([hour, count]) => {
        const hourIndex = parseInt(hour);
        hourlyData[hourIndex] = count;
    });

    // Update chart data and trigger re-render
    requestsChart.data.labels = hourlyLabels;
    requestsChart.data.datasets[0].data = hourlyData;
    requestsChart.update();

    // Update daily visitors chart
    const dailyLabels = [];
    const dailyData = [];
    
    // Convert date strings to readable format (e.g., "Jan 15")
    data.daily_data.forEach(([date, count]) => {
        const d = new Date(date);
        dailyLabels.push(d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }));
        dailyData.push(count);
    });

    // Update chart data and trigger re-render
    dailyChart.data.labels = dailyLabels;
    dailyChart.data.datasets[0].data = dailyData;
    dailyChart.update();
}

/**
 * Update the top pages table with new data
 * Displays the 5 most visited pages/endpoints
 * 
 * @param {Object} data - Statistics object containing:
 *   - top_pages: Array of [path, count] tuples
 */
function updateTopPages(data) {
    const tbody = document.getElementById('topPagesTable');
    
    // Handle case when there's no data
    if (data.top_pages.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" class="text-center">No data available</td></tr>';
        return;
    }

    // Build table rows from the data
    tbody.innerHTML = data.top_pages.map(([path, count]) => `
        <tr>
            <td><code>${path}</code></td>
            <td>${formatNumber(count)}</td>
            <td class="text-right">
                <span style="color: #00C853;">↗</span>
            </td>
        </tr>
    `).join('');
}

/**
 * Fetch latest data from API and update all dashboard components
 * This is the main update function called periodically
 * Handles errors gracefully and logs them to console
 */
async function updateDashboard() {
    try {
        // Fetch statistics from Flask API endpoint
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        // Update all dashboard components with fresh data
        updateStats(data);
        updateCharts(data);
        updateTopPages(data);
        
        // Update the "Last updated" timestamp in the footer
        const now = new Date();
        document.getElementById('lastUpdate').textContent = now.toLocaleTimeString();
    } catch (error) {
        console.error('Error fetching stats:', error);
        // Could add user-visible error notification here
    }
}

/**
 * Dashboard Initialization
 * Runs when the DOM is fully loaded
 * Sets up charts, loads initial data, and configures auto-refresh
 */
document.addEventListener('DOMContentLoaded', () => {
    // Initialize Chart.js charts
    initCharts();
    
    // Load initial data
    updateDashboard();
    
    // Set up auto-refresh: update dashboard every 5 seconds (5000 milliseconds)
    // This keeps the dashboard showing near real-time data
    setInterval(updateDashboard, 5000);
    
    // Manual refresh button click handler
    document.getElementById('refreshBtn').addEventListener('click', updateDashboard);
});
