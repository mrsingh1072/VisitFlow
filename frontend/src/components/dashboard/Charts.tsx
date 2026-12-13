import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ChartNoAxesCombined } from 'lucide-react'
import type { DashboardStats } from '../../types'
import { Panel } from '../common/UI'
const colors = ['#244C3B', '#678C72', '#A7C2AC', '#C4D7BF', '#DAD9CE']
export function PipelineChart({ stats }: { stats: DashboardStats }) {
  const data = [{ name: 'New', value: stats.new_leads }, { name: 'Contacted', value: stats.contacted_leads }, { name: 'Interested', value: stats.interested_leads }, { name: 'Converted', value: stats.converted_leads }, { name: 'Lost', value: stats.lost_leads }]
  return <Panel title="Lead pipeline" description="A clear picture of every opportunity." action={<span className="subtle-tag">All leads</span>}><div className="pipeline-chart">
    <div className="donut-wrap" role="img" aria-label={'Lead status distribution: ' + data.map(item => item.name + ' ' + item.value).join(', ')}>
      {stats.total_leads > 0 ? <ResponsiveContainer width="100%" height={218}><PieChart><Pie data={data.filter(item => item.value > 0)} dataKey="value" nameKey="name" innerRadius="61%" outerRadius="83%" paddingAngle={3} cornerRadius={4} isAnimationActive={false}>{data.filter(item => item.value > 0).map(item => <Cell key={item.name} fill={colors[data.indexOf(item)]} />)}</Pie><Tooltip formatter={value => String(value)} contentStyle={{ borderRadius: 12, borderColor: '#E8EAE5', fontSize: 12 }} /></PieChart></ResponsiveContainer> : <div className="empty-ring" />}
      <div className="donut-center"><strong>{stats.total_leads.toLocaleString('en-IN')}</strong><span>Total leads</span></div>
    </div><div className="chart-legend">{data.map((item, index) => <div key={item.name}><span style={{ background: colors[index] }} /><p>{item.name}</p><strong>{item.value.toLocaleString('en-IN')}</strong></div>)}</div>
  </div></Panel>
}
export function VisitsChart({ stats }: { stats: DashboardStats }) {
  const data = [{ name: 'Upcoming', value: stats.upcoming_visits }, { name: 'Completed', value: stats.completed_visits }, { name: 'Cancelled', value: stats.cancelled_visits }, { name: 'Other', value: Math.max(0, stats.total_visits - stats.upcoming_visits - stats.completed_visits - stats.cancelled_visits) }]
  return <Panel title="Visit overview" description="From the first tour to the next step." action={<span className="subtle-tag">{stats.total_visits} total</span>}>
    <div className="bar-chart" role="img" aria-label={'Site visit overview: ' + data.map(item => item.name + ' ' + item.value).join(', ')}>
      {stats.total_visits ? <ResponsiveContainer width="100%" height={214}><BarChart data={data} margin={{ top: 15, right: 10, left: -8, bottom: 4 }}><XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#626B60', fontSize: 11 }} interval={0} /><YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: '#626B60', fontSize: 11 }} width={35} /><Tooltip cursor={{ fill: '#F7F7F4' }} contentStyle={{ borderRadius: 12, borderColor: '#E8EAE5', fontSize: 12 }} /><Bar dataKey="value" name="Visits" fill="#244C3B" radius={[5, 5, 0, 0]} maxBarSize={35} isAnimationActive={false}>{data.map((item, index) => <Cell key={item.name} fill={colors[index]} />)}</Bar></BarChart></ResponsiveContainer> : <div className="chart-empty"><ChartNoAxesCombined size={32} strokeWidth={1.3} /><strong>Your visits will take shape here</strong><p>Schedule a site visit to start tracking progress.</p></div>}
    </div><p className="chart-footnote">Other includes past visits still scheduled or rescheduled.</p>
  </Panel>
}
