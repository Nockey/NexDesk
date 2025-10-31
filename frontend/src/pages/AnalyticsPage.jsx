import { useEffect, useState } from 'react';
import { getDashboardStats, getSlaReport, getTeamPerformance } from '../lib/mock-data';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { StatCard } from '../components/StatCard';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/Table';
import { StatusBadge } from '../components/StatusBadge';
import { PriorityBadge } from '../components/PriorityBadge';
import { Badge } from '../components/ui/Badge';
import { toast } from 'sonner';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Ticket, AlertTriangle, CheckCircle, Clock } from 'lucide-react';
import { formatDate } from '../lib/utils';

const STATUS_COLORS = {
  new: '#3b82f6',
  assigned: '#6366f1',
  in_progress: '#f59e0b',
  on_hold: '#6b7280',
  resolved: '#10b981',
  closed: '#8b5cf6',
  reopened: '#ef4444',
};

export function AnalyticsPage() {
  const [stats, setStats] = useState(null);
  const [slaReport, setSlaReport] = useState([]);
  const [teamPerformance, setTeamPerformance] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      setIsLoading(true);
      const [statsData, slaData, teamData] = await Promise.all([
        getDashboardStats(),
        getSlaReport(),
        getTeamPerformance(),
      ]);
      setStats(statsData);
      setSlaReport(slaData);
      setTeamPerformance(teamData);
    } catch (error) {
      toast.error('Failed to load analytics data');
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading analytics...</p>
        </div>
      </div>
    );
  }

  // Prepare chart data
  const statusChartData = stats ? [
    { name: 'New', value: stats.new_tickets, color: STATUS_COLORS.new },
    { name: 'Assigned', value: stats.assigned_tickets, color: STATUS_COLORS.assigned },
    { name: 'In Progress', value: stats.in_progress_tickets, color: STATUS_COLORS.in_progress },
    { name: 'On Hold', value: stats.on_hold_tickets, color: STATUS_COLORS.on_hold },
    { name: 'Resolved', value: stats.resolved_tickets, color: STATUS_COLORS.resolved },
    { name: 'Closed', value: stats.closed_tickets, color: STATUS_COLORS.closed },
    { name: 'Reopened', value: stats.reopened_tickets, color: STATUS_COLORS.reopened },
  ] : [];

  const slaBreachedCount = slaReport.filter(t => t.sla_breached).length;
  const slaCompliantCount = slaReport.length - slaBreachedCount;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Analytics Dashboard</h1>
        <p className="text-muted-foreground">
          Comprehensive view of ticket metrics and team performance
        </p>
      </div>

      {/* Stats Overview */}
      {stats && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Total Tickets"
            value={stats.total_tickets}
            icon={Ticket}
            description="All time tickets"
          />
          <StatCard
            title="Active Tickets"
            value={stats.new_tickets + stats.assigned_tickets + stats.in_progress_tickets + stats.reopened_tickets}
            icon={Clock}
            description="Needs attention"
          />
          <StatCard
            title="Resolved"
            value={stats.resolved_tickets}
            icon={CheckCircle}
            description="Successfully closed"
          />
          <StatCard
            title="SLA Breached"
            value={slaBreachedCount}
            icon={AlertTriangle}
            description={`Out of ${slaReport.length} open`}
          />
        </div>
      )}

      {/* Charts Section */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Status Distribution */}
        <Card>
          <CardHeader>
            <CardTitle>Ticket Status Distribution</CardTitle>
            <CardDescription>Breakdown by current status</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={statusChartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6">
                  {statusChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* SLA Compliance */}
        <Card>
          <CardHeader>
            <CardTitle>SLA Compliance</CardTitle>
            <CardDescription>Open tickets SLA status</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={[
                    { name: 'Compliant', value: slaCompliantCount, color: '#10b981' },
                    { name: 'Breached', value: slaBreachedCount, color: '#ef4444' },
                  ]}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                  outerRadius={100}
                  fill="#8884d8"
                  dataKey="value"
                >
                  <Cell fill="#10b981" />
                  <Cell fill="#ef4444" />
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Team Performance */}
      <Card>
        <CardHeader>
          <CardTitle>Team Performance</CardTitle>
          <CardDescription>Resolved tickets by engineer</CardDescription>
        </CardHeader>
        <CardContent>
          {teamPerformance.length === 0 ? (
            <p className="text-center text-muted-foreground py-8">No performance data available</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={teamPerformance}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="engineer_name" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="resolved_count" fill="#3b82f6" name="Resolved Tickets" />
                </BarChart>
              </ResponsiveContainer>
              <Table className="mt-6">
                <TableHeader>
                  <TableRow>
                    <TableHead>Engineer</TableHead>
                    <TableHead>Resolved Count</TableHead>
                    <TableHead>Avg Resolution Time</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {teamPerformance.map((eng) => (
                    <TableRow key={eng.engineer_id}>
                      <TableCell className="font-medium">{eng.engineer_name}</TableCell>
                      <TableCell>
                        <Badge variant="success">{eng.resolved_count}</Badge>
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {eng.avg_resolution_time_hrs 
                          ? `${eng.avg_resolution_time_hrs.toFixed(1)}h` 
                          : 'N/A'}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          )}
        </CardContent>
      </Card>

      {/* SLA Breach Report */}
      <Card>
        <CardHeader>
          <CardTitle>SLA Breach Report</CardTitle>
          <CardDescription>
            Open tickets with SLA status ({slaBreachedCount} breached)
          </CardDescription>
        </CardHeader>
        <CardContent>
          {slaReport.length === 0 ? (
            <p className="text-center text-muted-foreground py-8">No open tickets</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Priority</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead>SLA Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {slaReport.map((ticket) => (
                  <TableRow key={ticket.ticket_id}>
                    <TableCell className="font-medium">#{ticket.ticket_id}</TableCell>
                    <TableCell className="max-w-xs truncate">
                      {ticket.issue_description}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={ticket.status} />
                    </TableCell>
                    <TableCell>
                      <PriorityBadge priority={ticket.priority} />
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {formatDate(ticket.created_at)}
                    </TableCell>
                    <TableCell>
                      {ticket.sla_breached ? (
                        <Badge variant="destructive">Breached</Badge>
                      ) : (
                        <Badge variant="success">On Track</Badge>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
