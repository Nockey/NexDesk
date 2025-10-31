import { Badge } from './ui/Badge';

const statusConfig = {
  new: { variant: 'info', label: 'New' },
  assigned: { variant: 'secondary', label: 'Assigned' },
  in_progress: { variant: 'warning', label: 'In Progress' },
  on_hold: { variant: 'outline', label: 'On Hold' },
  resolved: { variant: 'success', label: 'Resolved' },
  closed: { variant: 'default', label: 'Closed' },
  reopened: { variant: 'destructive', label: 'Reopened' },
};

export function StatusBadge({ status }) {
  const config = statusConfig[status] || { variant: 'default', label: status };
  return <Badge variant={config.variant}>{config.label}</Badge>;
}
