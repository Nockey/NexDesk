import { useEffect, useState } from 'react';
import { getUnassignedTickets, getEngineers, assignTicket } from '../lib/mock-data';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Select } from '../components/ui/Select';
import { Label } from '../components/ui/Label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/Table';
import { StatusBadge } from '../components/StatusBadge';
import { PriorityBadge } from '../components/PriorityBadge';
import { SeverityBadge } from '../components/SeverityBadge';
import { toast } from 'sonner';
import { RefreshCw, UserCheck } from 'lucide-react';
import { formatDate } from '../lib/utils';

export function UnassignedTicketsPage() {
  const [tickets, setTickets] = useState([]);
  const [engineers, setEngineers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [selectedEngineer, setSelectedEngineer] = useState('');
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setIsLoading(true);
      const [ticketsData, engineersData] = await Promise.all([
        getUnassignedTickets(),
        getEngineers(),
      ]);
      setTickets(ticketsData);
      setEngineers(engineersData);
      if (engineersData.length > 0) {
        setSelectedEngineer(engineersData[0].user_id.toString());
      }
    } catch (error) {
      toast.error('Failed to load data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleAssignSubmit = async (e) => {
    e.preventDefault();
    setActionLoading(true);

    try {
      await assignTicket(selectedTicket.ticket_id, parseInt(selectedEngineer));
      toast.success('Ticket assigned successfully!');
      setShowAssignModal(false);
      loadData();
    } catch (error) {
      toast.error(error.message || 'Failed to assign ticket');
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
          <h1 className="text-3xl font-bold">Unassigned Queue</h1>
          <p className="text-muted-foreground">
            New and reopened tickets awaiting assignment
          </p>
        </div>
        <Button variant="outline" onClick={loadData}>
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Pending Tickets ({tickets.length})</CardTitle>
          <CardDescription>Assign these tickets to available engineers</CardDescription>
        </CardHeader>
        <CardContent>
          {tickets.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground">No unassigned tickets</p>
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
                          setShowAssignModal(true);
                        }}
                      >
                        <UserCheck className="h-3 w-3 mr-1" />
                        Assign
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Assign Modal */}
      {showAssignModal && selectedTicket && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle>Assign Ticket</CardTitle>
              <CardDescription>
                Assign Ticket #{selectedTicket.ticket_id} to an engineer
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleAssignSubmit}>
              <CardContent className="space-y-4">
                <div className="p-3 bg-muted rounded-lg">
                  <p className="text-sm font-medium mb-1">Ticket Details</p>
                  <p className="text-sm text-muted-foreground">
                    {selectedTicket.issue_description.slice(0, 100)}...
                  </p>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="engineer">Select Engineer *</Label>
                  <Select
                    id="engineer"
                    value={selectedEngineer}
                    onChange={(e) => setSelectedEngineer(e.target.value)}
                    required
                  >
                    {engineers.map((eng) => (
                      <option key={eng.user_id} value={eng.user_id}>
                        {eng.name} ({eng.email})
                      </option>
                    ))}
                  </Select>
                </div>
              </CardContent>
              <div className="flex gap-2 p-6 pt-0">
                <Button type="submit" className="flex-1" disabled={actionLoading}>
                  {actionLoading ? 'Assigning...' : 'Assign Ticket'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setShowAssignModal(false)}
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
