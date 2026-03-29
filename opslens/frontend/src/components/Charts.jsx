import {
  Chart as ChartJS,
  CategoryScale, LinearScale, BarElement,
  ArcElement, Tooltip, Legend,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend)

const SEV_ORDER  = ['critical','high','medium','low']
const SEV_COLORS = { critical:'#fb4570', high:'#ff7240', medium:'#fbbf24', low:'#2e3a4a' }
const SEV_LABELS = { critical:'Critical',  high:'High',    medium:'Medium',  low:'Low' }
const TYPE_PAL   = ['#00d4ff','#a3e635','#fbbf24','#fb4570','#9f7aea','#fb923c','#34d399','#f472b6']

const FONT = { family: "'Geist Mono', monospace", size: 11 }
const TICK = { color: '#5c6878', font: FONT }
const TIP  = {
  backgroundColor: '#101620',
  borderColor: '#1c2a3a',
  borderWidth: 1,
  titleColor: '#f0f2f5',
  bodyColor: '#a0aab8',
  padding: 11,
  cornerRadius: 6,
  titleFont: FONT,
  bodyFont:  FONT,
  displayColors: false,
}

export default function Charts({ issues }) {
  if (!issues?.length) return null

  const sevCounts = {}
  issues.forEach(i => {
    const k = (i.severity || 'low').toLowerCase()
    sevCounts[k] = (sevCounts[k] || 0) + 1
  })
  const sevKeys   = SEV_ORDER.filter(k => sevCounts[k] > 0)
  const sevValues = sevKeys.map(k => sevCounts[k])
  const sevColors = sevKeys.map(k => SEV_COLORS[k])

  const typeCounts = {}
  issues.forEach(i => {
    const t = (i.type || 'other').replace(/_/g, ' ')
    typeCounts[t] = (typeCounts[t] || 0) + 1
  })
  const typeEntries = Object.entries(typeCounts).sort((a,b) => b[1]-a[1])
  const typeLabels  = typeEntries.map(([k]) => k)
  const typeValues  = typeEntries.map(([,v]) => v)
  const typeColors  = TYPE_PAL.slice(0, typeLabels.length)
  const total       = issues.length

  const barOptions = {
    responsive: true, maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        ...TIP,
        callbacks: { label: ctx => `  ${ctx.parsed.y} issue${ctx.parsed.y!==1?'s':''}` },
      },
    },
    scales: {
      x: {
        ticks: { ...TICK, callback: (_,i) => SEV_LABELS[sevKeys[i]] || sevKeys[i] },
        grid: { display: false }, border: { color: '#1c2a3a' },
      },
      y: {
        ticks: { ...TICK, stepSize: 1 },
        grid: { color: '#1c2a3a' }, border: { color: '#1c2a3a' }, min: 0,
      },
    },
  }

  const donutOptions = {
    responsive: true, maintainAspectRatio: false, cutout: '64%',
    plugins: {
      legend: {
        position: 'right',
        labels: {
          color: '#a0aab8', font: FONT, boxWidth: 10, boxHeight: 10, padding: 12,
          generateLabels: chart => chart.data.labels.map((label, i) => ({
            text: `${label}  ${chart.data.datasets[0].data[i]}`,
            fillStyle: chart.data.datasets[0].backgroundColor[i],
            strokeStyle: 'transparent',
            index: i,
          })),
        },
      },
      tooltip: {
        ...TIP,
        callbacks: {
          label: ctx => {
            const pct = ((ctx.parsed / total)*100).toFixed(0)
            return `  ${ctx.parsed} issue${ctx.parsed!==1?'s':''} · ${pct}%`
          },
        },
      },
    },
  }

  const barData = {
    labels: sevKeys,
    datasets: [{
      data: sevValues,
      backgroundColor: sevColors,
      hoverBackgroundColor: sevColors.map(c => c+'bb'),
      borderRadius: 4, borderSkipped: false, barPercentage: 0.5,
    }],
  }

  const donutData = {
    labels: typeLabels,
    datasets: [{
      data: typeValues,
      backgroundColor: typeColors,
      hoverBackgroundColor: typeColors.map(c => c+'bb'),
      borderWidth: 0, hoverOffset: 5,
    }],
  }

  return (
    <div className="charts-grid">
      <div className="chart-card">
        <div className="chart-header">
          <div>
            <div className="chart-title">Issues by Severity</div>
            <div className="chart-subtitle">Critical → low breakdown</div>
          </div>
          <div>
            <div className="chart-total">{total}</div>
            <div className="chart-total-label">issues</div>
          </div>
        </div>
        <div className="chart-canvas-wrap">
          <Bar data={barData} options={barOptions} />
        </div>
      </div>

      <div className="chart-card">
        <div className="chart-header">
          <div>
            <div className="chart-title">Issues by Type</div>
            <div className="chart-subtitle">Problem category distribution</div>
          </div>
          <div>
            <div className="chart-total">{typeLabels.length}</div>
            <div className="chart-total-label">categories</div>
          </div>
        </div>
        <div className="chart-canvas-wrap">
          <Doughnut data={donutData} options={donutOptions} />
        </div>
      </div>
    </div>
  )
}
