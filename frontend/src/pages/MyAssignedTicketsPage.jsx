import { useEffect, useState } from 'react';
import { getMyAssignedTickets, updateTicketStatus } from '../lib/mock-data';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Textarea } from '../components/ui/Textarea';
import { Label } from '../components/ui/Label';
import { Select } from '../components/ui/Select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/Table';
import { StatusBadge } from '../components/StatusBadge';
import { PriorityBadge } from '../components/PriorityBadge';
import { SeverityBadge } from '../components/SeverityBadge';
import { toast } from 'sonner';
import { RefreshCw, Edit } from 'lucide-react';
import { formatDate } from '../lib/utils';

export function MyAssignedTicketsPage() {
  const [tickets, setTickets] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [showStatusModal, setShowStatusModal] = useState(false);
  const [statusData, setStatusData] = useState({ status: '', note: '' });
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadTickets();
  }, []);

  const loadTickets = async () => {
    try {
      setIsLoading(true);
      const data = await getMyAssignedTickets();
      setTickets(data);
    } catch (error) {
      toast.error('Failed to load tickets');
    } finally {
      setIsLoading(false);
    }
  };

  const handleStatusSubmit = async (e) => {
    e.preventDefault();
    setActionLoading(true);

    try {
      await updateTicketStatus(
        selectedTicket.ticket_id,
        statusData.status,
        statusData.note
      );
      toast.success('Ticket status updated successfully!');
      setShowStatusModal(false);
      setStatusData({ status: '', note: '' });
      loadTickets();
    } catch (error) {
      toast.error(error.message || 'Failed to update status');
    } finally {
      setActionLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading tickets...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">My Assigned Tickets</h1>
          <p className="text-muted-foreground">
            Tickets currently assigned to you
          </p>
        </div>
        <Button variant="outline" onClick={loadTickets}>
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Active Tickets ({tickets.length})</CardTitle>
          <CardDescription>Work on these tickets and update their status</CardDescription>
        </CardHeader>
        <CardContent>
          {tickets.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground">No assigned tickets</p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Priority</TableHead>
                  <TableHead>Severity</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {tickets.map((ticket) => (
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
                    <TableCell>
                      <SeverityBadge severity={ticket.severity} />
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {formatDate(ticket.created_at)}
                    </TableCell>
                    <TableCell>
                      <Button
                        size="sm"
                        onClick={() => {
                          setSelectedTicket(ticket);
                          setStatusData({ status: ticket.status, note: '' });
                          setShowStatusModal(true);
                        }}
                      >
                        <Edit className="h-3 w-3 mr-1" />
                        Update
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Status Update Modal */}
      {showStatusModal && selectedTicket && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle>Update Ticket Status</CardTitle>
              <CardDescription>
                Update status for Ticket #{selectedTicket.ticket_id}
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleStatusSubmit}>
              <CardContent className="space-y-4">
                <div className="p-3 bg-muted rounded-lg">
                  <p className="text-sm font-medium mb-1">Current Status</p>
                  <StatusBadge status={selectedTicket.status} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="status">New Status *</Label>
                  <Select
                    id="status"
                    value={statusData.status}
                    onChange={(e) =>
                      setStatusData({ ...statusData, status: e.target.value })
                    }
                    required
                  >
                    <option value="in_progress">In Progress</option>
                    <option value="on_hold">On Hold</option>
                    <option value="resolved">Resolved</option>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="note">Action Note (min 5 characters) *</Label>
                  <Textarea
                    id="note"
                    placeholder="Describe what you did or what's the current situation..."
                    value={statusData.note}
                    onChange={(e) =>
                      setStatusData({ ...statusData, note: e.target.value })
                    }
                    required
                    rows={4}
                  />
                </div>
              </CardContent>
              <div className="flex gap-2 p-6 pt-0">
                <Button
                  type="submit"
                  className="flex-1"
                  disabled={actionLoading || statusData.note.length < 5}
                >
                  {actionLoading ? 'Updating...' : 'Update Status'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowStatusModal(false);
                    setStatusData({ status: '', note: '' });
                  }}
                  disabled={actionLoading}
                >
                  Cancel
                </Button>
              </div>
            </form>
          </Card>
        </div>
      )}
    </div>
  );
}
