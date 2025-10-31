import { useEffect, useState } from 'react';
import { useAuth } from '../lib/auth-context';
import { getMyCreatedTickets, getMyAssignedTickets, getUnassignedTickets, getDashboardStats } from '../lib/mock-data';
import { StatCard } from '../components/StatCard';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Ticket, Clock, CheckCircle, AlertCircle, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';

export function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [recentTickets, setRecentTickets] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, [user]);

  const loadDashboardData = async () => {
    try {
      setIsLoading(true);

      if (user?.role === 'manager') {
        const dashStats = await getDashboardStats();
        setStats(dashStats);
      } else if (user?.role === 'customer') {
        const tickets = await getMyCreatedTickets();
        setRecentTickets(tickets.slice(0, 5));
      } else if (user?.role === 'engineer') {
        const tickets = await getMyAssignedTickets();
        setRecentTickets(tickets.slice(0, 5));
      } else if (user?.role === 'agent') {
        const tickets = await getUnassignedTickets();
        setRecentTickets(tickets.slice(0, 5));
      }
    } catch (error) {
      toast.error('Failed to load dashboard data');
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Welcome back, {user?.name}! Here's your overview.
        </p>
      </div>

      {user?.role === 'manager' && stats && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Total Tickets"
            value={stats.total_tickets}
            icon={Ticket}
            description="All time"
          />
          <StatCard
            title="New Tickets"
            value={stats.new_tickets + stats.reopened_tickets}
            icon={AlertCircle}
            description="Needs attention"
          />
          <StatCard
            title="In Progress"
            value={stats.in_progress_tickets + stats.assigned_tickets}
            icon={Clock}
            description="Active work"
          />
          <StatCard
            title="Resolved"
            value={stats.resolved_tickets}
            icon={CheckCircle}
            description="Successfully closed"
          />
        </div>
      )}

      {user?.role !== 'manager' && (
        <Card>
          <CardHeader>
            <CardTitle>Recent Tickets</CardTitle>
            <CardDescription>
              Your latest {user?.role === 'customer' ? 'created' : user?.role === 'engineer' ? 'assigned' : 'unassigned'} tickets
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recentTickets.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">
                No tickets found
              </p>
            ) : (
              <div className="space-y-2">
                {recentTickets.map((ticket) => (
                  <div
                    key={ticket.ticket_id}
                    className="flex items-center justify-between p-3 rounded-lg border hover:bg-accent transition-colors"
                  >
                    <div>
                      <p className="font-medium">Ticket #{ticket.ticket_id}</p>
                      <p className="text-sm text-muted-foreground">
                        {ticket.issue_description.slice(0, 60)}...
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-medium capitalize">{ticket.status.replace('_', ' ')}</p>
                      <p className="text-xs text-muted-foreground capitalize">{ticket.priority}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
