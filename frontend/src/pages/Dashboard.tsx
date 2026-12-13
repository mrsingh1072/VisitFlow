import { Link } from 'react-router-dom'
import { ArrowRight, ArrowUpRight, CalendarDays, CircleCheck, Clock3, Plus, Sprout, Target, Users } from 'lucide-react'
import { useDashboard, useFollowUps } from '../hooks/useData'
import { LeadName } from '../components/common/LeadPicker'
import { Avatar, Badge, EmptyState, ErrorState, PageHeader, Panel, RefreshButton, Skeleton } from '../components/common/UI'
import { PipelineChart, VisitsChart } from '../components/dashboard/Charts'
import { dateLabel, timeLabel, visitDateTime } from '../utils/format'
export default function Dashboard() {
  const query = useDashboard(), followups = useFollowUps({ status: 'Pending', page_size: 5 })
  const stats = query.data
  const cards = stats ? [
    { label: 'Total leads', value: stats.total_leads, icon: Users, caption: 'Across your pipeline', path: '/leads' },
    { label: 'New leads', value: stats.new_leads, icon: Sprout, caption: 'Fresh opportunities', path: '/leads?status=New' },
    { label: 'Interested leads', value: stats.interested_leads, icon: Target, caption: 'Ready for the next step', path: '/leads?status=Interested' },
    { label: 'Converted leads', value: stats.converted_leads, icon: CircleCheck, caption: 'Opportunities realized', path: '/leads?status=Converted' },
    { label: 'Upcoming visits', value: stats.upcoming_visits, icon: CalendarDays, caption: 'Scheduled or rescheduled', path: '/visits' },
    { label: 'Pending follow-ups', value: stats.pending_followups, icon: Clock3, caption: 'Conversations to continue', path: '/follow-ups?status=Pending' },
  ] : []
  return <>
    <PageHeader title="Your business, at a glance." description="A clearer view of your leads, visits, and next conversations." eyebrow="WORKSPACE OVERVIEW" actions={<><RefreshButton loading={query.loading} onClick={() => { void query.refetch(); void followups.refetch() }} /><Link className="btn btn-primary" to="/leads?new=1"><Plus size={16} />Add lead</Link></>} />
    {query.error && <ErrorState message={query.error} onRetry={() => void query.refetch()} />}
    {!stats && query.loading && <div className="dashboard-skeleton" role="status" aria-label="Loading dashboard"><div className="kpi-grid">{Array.from({ length: 6 }, (_, index) => <div className="kpi-card" key={index}><span className="skeleton line" /><span className="skeleton short" /></div>)}</div><Skeleton rows={5} /></div>}
    {stats && <><div className="kpi-grid">{cards.map((card, index) => <Link key={card.label} className={'kpi-card ' + (index === 0 ? 'featured' : '')} to={card.path}><div className="kpi-top"><span>{card.label}</span><card.icon size={17} strokeWidth={1.6} /></div><strong>{card.value.toLocaleString('en-IN')}</strong><div className="kpi-bottom"><span>{card.caption}</span><ArrowUpRight size={13} /></div></Link>)}</div>
      <div className="chart-grid"><PipelineChart stats={stats} /><VisitsChart stats={stats} /></div>
      <div className="dashboard-lists"><Panel title="Recent leads" description="Your latest enquiries, ready for a conversation." action={<Link className="text-link" to="/leads">View all<ArrowRight size={14} /></Link>}>
        {stats.recent_leads.length ? <div className="table-wrap"><table className="data-table compact-table"><thead><tr><th>Customer</th><th>Location</th><th>Status</th><th>Added</th></tr></thead><tbody>{stats.recent_leads.map(lead => <tr key={lead.id}><td data-label="Customer"><div className="customer-cell"><Avatar name={lead.name} /><div><Link className="record-name" to={'/leads/' + lead.id}>{lead.name}</Link><small>{lead.phone}</small></div></div></td><td data-label="Location">{lead.preferred_location}</td><td data-label="Status"><Badge status={lead.status} /></td><td data-label="Added" className="muted">{dateLabel(lead.created_at, { year: undefined })}</td></tr>)}</tbody></table></div> : <EmptyState compact icon={Users} title="Your next opportunity starts here" description="Add your first lead and keep every conversation in one place." action={<Link className="btn btn-secondary" to="/leads?new=1"><Plus size={15} />Add first lead</Link>} />}
      </Panel><Panel title="Upcoming site visits" description="The next properties on your calendar." action={<Link className="text-link" to="/visits">View all<ArrowRight size={14} /></Link>}>
        {stats.upcoming_site_visits.length ? <div className="agenda-list">{stats.upcoming_site_visits.map(visit => <Link to={'/visits?visit=' + visit.id} className="agenda-item" key={visit.id}><div className="date-tile"><small>{dateLabel(visit.visit_date, { day: undefined, year: undefined })}</small><strong>{dateLabel(visit.visit_date, { month: undefined, year: undefined })}</strong></div><div className="agenda-copy"><strong>{visit.property_name}</strong><span>{visit.property_location}</span><small>{timeLabel(visitDateTime(visit.visit_date, visit.visit_time))} IST</small></div><ArrowUpRight size={16} /></Link>)}</div> : <EmptyState compact icon={CalendarDays} title="A little room on your calendar" description="Schedule a property visit when your customer is ready." action={<Link className="btn btn-secondary" to="/visits?new=1">Schedule visit<ArrowRight size={14} /></Link>} />}
      </Panel></div>
    </>}
    <Panel title="Follow-ups to keep moving" description="Small next steps. Stronger customer relationships." action={<Link className="text-link" to="/follow-ups?status=Pending">View all<ArrowRight size={14} /></Link>} className="followup-panel">
      {followups.error && <ErrorState compact message={followups.error} onRetry={() => void followups.refetch()} />}
      {followups.loading && !followups.data ? <Skeleton rows={2} /> : followups.data && (followups.data.items.length ? <div className="followup-preview-grid">{followups.data.items.map(item => <div className="followup-preview" key={item.id}><span className="followup-dot" /><div><Link className="record-name" to={'/follow-ups?followup=' + item.id}>{item.title}</Link><LeadName id={item.lead_id} /><p>{dateLabel(item.due_date)} · {timeLabel(item.due_date)} IST</p></div><Badge status={item.status} /></div>)}</div> : <EmptyState compact icon={CircleCheck} title="Nothing waiting in the wings" description="Create a follow-up to remember the next conversation." action={<Link className="text-link" to="/follow-ups?new=1">Create follow-up<ArrowRight size={14} /></Link>} />)}
    </Panel>
  </>
}
