import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { createTicket, getCategories } from '../lib/mock-data';
import { useAuth } from '../lib/auth-context';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Textarea } from '../components/ui/Textarea';
import { Label } from '../components/ui/Label';
import { Select } from '../components/ui/Select';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { toast } from 'sonner';
import { Send, Sparkles } from 'lucide-react';

export function CreateTicketPage() {
  const [formData, setFormData] = useState({
    issue_description: '',
    category_name: '',
    severity: 'low',
    priority: 'low',
    customer_email: '',
  });
  const [categories, setCategories] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isCategoriesLoading, setIsCategoriesLoading] = useState(true);
  const navigate = useNavigate();
  const { user } = useAuth();

  useEffect(() => {
    loadCategories();
  }, []);

  const loadCategories = async () => {
    try {
      const data = await getCategories();
      setCategories(data);
      if (data.length > 0) {
        setFormData((prev) => ({ ...prev, category_name: data[0].category_name }));
      }
    } catch (error) {
      toast.error('Failed to load categories');
    } finally {
      setIsCategoriesLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      const ticketData = {
        issue_description: formData.issue_description,
        category_name: formData.category_name,
        severity: formData.severity,
        priority: formData.priority,
      };

      // If agent is creating for customer
      if (user?.role === 'agent' && formData.customer_email) {
        ticketData.customer_email = formData.customer_email;
      }

      const newTicket = await createTicket(ticketData);
      toast.success(
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-yellow-500" />
          <span>Ticket created! AI has analyzed severity.</span>
        </div>
      );
      navigate('/tickets/my');
    } catch (error) {
      toast.error(error.message || 'Failed to create ticket');
    } finally {
      setIsLoading(false);
    }
  };

  if (isCategoriesLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading form...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Create New Ticket</h1>
        <p className="text-muted-foreground">
          Describe your issue and our AI will help prioritize it.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Ticket Details</CardTitle>
          <CardDescription>
            Provide as much detail as possible for faster resolution
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            {user?.role === 'agent' && (
              <div className="space-y-2">
                <Label htmlFor="customer_email">Customer Email (Optional)</Label>
                <Input
                  id="customer_email"
                  name="customer_email"
                  type="email"
                  placeholder="customer@example.com"
                  value={formData.customer_email}
                  onChange={handleChange}
                  disabled={isLoading}
                />
                <p className="text-xs text-muted-foreground">
                  Leave empty to create ticket for yourself
                </p>
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="issue_description">Issue Description *</Label>
              <Textarea
                id="issue_description"
                name="issue_description"
                placeholder="Describe the issue in detail (minimum 10 characters)..."
                value={formData.issue_description}
                onChange={handleChange}
                required
                disabled={isLoading}
                rows={6}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="category_name">Category *</Label>
              <Select
                id="category_name"
                name="category_name"
                value={formData.category_name}
                onChange={handleChange}
                required
                disabled={isLoading}
              >
                {categories.map((cat) => (
                  <option key={cat.category_id} value={cat.category_name}>
                    {cat.category_name}
                  </option>
                ))}
              </Select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="severity">Initial Severity</Label>
                <Select
                  id="severity"
                  name="severity"
                  value={formData.severity}
                  onChange={handleChange}
                  disabled={isLoading}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </Select>
                <p className="text-xs text-muted-foreground">
                  AI will suggest final severity
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="priority">Initial Priority</Label>
                <Select
                  id="priority"
                  name="priority"
                  value={formData.priority}
                  onChange={handleChange}
                  disabled={isLoading}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </Select>
                <p className="text-xs text-muted-foreground">
                  AI will adjust if needed
                </p>
              </div>
            </div>

            <div className="flex gap-3 pt-4">
              <Button type="submit" className="flex-1" disabled={isLoading}>
                {isLoading ? (
                  <>
                    <div className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent mr-2"></div>
                    Creating...
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4 mr-2" />
                    Submit Ticket
                  </>
                )}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate(-1)}
                disabled={isLoading}
              >
                Cancel
              </Button>
            </div>
          </CardContent>
        </form>
      </Card>
    </div>
  );
}
