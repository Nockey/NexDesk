import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getMyCreatedTickets, reopenTicket, submitFeedback } from '../lib/mock-data';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Textarea } from '../components/ui/Textarea';
import { Label } from '../components/ui/Label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/Table';
import { StatusBadge } from '../components/StatusBadge';
import { PriorityBadge } from '../components/PriorityBadge';
import { SeverityBadge } from '../components/SeverityBadge';
import { Badge } from '../components/ui/Badge';
import { toast } from 'sonner';
import { RefreshCw, Star, MessageSquare, RotateCcw } from 'lucide-react';
import { formatDate } from '../lib/utils';

export function MyTicketsPage() {
  const [tickets, setTickets] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [showFeedbackModal, setShowFeedbackModal] = useState(false);
  const [showReopenModal, setShowReopenModal] = useState(false);
  const [feedbackData, setFeedbackData] = useState({ rating: 5, comment: '' });
  const [reopenNote, setReopenNote] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    loadTickets();
  }, []);

  const loadTickets = async () => {
    try {
      setIsLoading(true);
      const data = await getMyCreatedTickets();
      setTickets(data);
    } catch (error) {
      toast.error('Failed to load tickets');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFeedbackSubmit = async (e) => {
    e.preventDefault();
    setActionLoading(true);

    try {
      await submitFeedback(
        selectedTicket.ticket_id,
        feedbackData.rating,
        feedbackData.comment
      );
      toast.success('Feedback submitted successfully!');
      setShowFeedbackModal(false);
      setFeedbackData({ rating: 5, comment: '' });
      loadTickets();
    } catch (error) {
      toast.error(error.message || 'Failed to submit feedback');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReopenSubmit = async (e) => {
    e.preventDefault();
    setActionLoading(true);

    try {
      await reopenTicket(selectedTicket.ticket_id, reopenNote);
      toast.success('Ticket reopened successfully!');
      setShowReopenModal(false);
      setReopenNote('');
      loadTickets();
    } catch (error) {
      toast.error(error.message || 'Failed to reopen ticket');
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
          <h1 className="text-3xl font-bold">My Tickets</h1>
          <p className="text-muted-foreground">
            Track and manage your submitted tickets
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={loadTickets}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          <Button onClick={() => navigate('/tickets/create')}>
            Create New Ticket
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>All Tickets ({tickets.length})</CardTitle>
          <CardDescription>Your ticket history</CardDescription>
        </CardHeader>
        <CardContent>
          {tickets.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground mb-4">No tickets found</p>
              <Button onClick={() => navigate('/tickets/create')}>
                Create Your First Ticket
              </Button>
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
                      <div className="flex gap-2">
                        {(ticket.status === 'resolved' || ticket.status === 'closed') && !ticket.feedback && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setSelectedTicket(ticket);
                              setShowFeedbackModal(true);
                            }}
                          >
                            <Star className="h-3 w-3 mr-1" />
                            Feedback
                          </Button>
                        )}
                        {ticket.feedback && (
                          <Badge variant="success" className="text-xs">
                            ⭐ {ticket.feedback.rating}/5
                          </Badge>
                        )}
                        {(ticket.status === 'resolved' || ticket.status === 'closed') && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setSelectedTicket(ticket);
                              setShowReopenModal(true);
                            }}
                          >
                            <RotateCcw className="h-3 w-3 mr-1" />
                            Reopen
                          </Button>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Feedback Modal */}
      {showFeedbackModal && selectedTicket && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle>Submit Feedback</CardTitle>
              <CardDescription>
                Rate your experience for Ticket #{selectedTicket.ticket_id}
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleFeedbackSubmit}>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="rating">Rating (1-5 stars)</Label>
                  <div className="flex gap-2">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        onClick={() => setFeedbackData({ ...feedbackData, rating: star })}
                        className="text-3xl transition-transform hover:scale-110"
                      >
                        {star <= feedbackData.rating ? '⭐' : '☆'}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="comment">Comment (Optional)</Label>
                  <Textarea
                    id="comment"
                    placeholder="Share your experience..."
                    value={feedbackData.comment}
                    onChange={(e) =>
                      setFeedbackData({ ...feedbackData, comment: e.target.value })
                    }
                    rows={4}
                  />
                </div>
              </CardContent>
              <div className="flex gap-2 p-6 pt-0">
                <Button type="submit" className="flex-1" disabled={actionLoading}>
                  {actionLoading ? 'Submitting...' : 'Submit Feedback'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowFeedbackModal(false);
                    setFeedbackData({ rating: 5, comment: '' });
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

      {/* Reopen Modal */}
      {showReopenModal && selectedTicket && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle>Reopen Ticket</CardTitle>
              <CardDescription>
                Why do you need to reopen Ticket #{selectedTicket.ticket_id}?
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleReopenSubmit}>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="reopen_note">Reason (minimum 5 characters) *</Label>
                  <Textarea
                    id="reopen_note"
                    placeholder="Explain why you're reopening this ticket..."
                    value={reopenNote}
                    onChange={(e) => setReopenNote(e.target.value)}
                    required
                    rows={4}
                  />
                </div>
              </CardContent>
              <div className="flex gap-2 p-6 pt-0">
                <Button type="submit" className="flex-1" disabled={actionLoading || reopenNote.length < 5}>
                  {actionLoading ? 'Reopening...' : 'Reopen Ticket'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowReopenModal(false);
                    setReopenNote('');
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
