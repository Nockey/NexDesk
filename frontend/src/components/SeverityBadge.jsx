import { Badge } from './ui/Badge';
import { AlertTriangle, AlertCircle, Info } from 'lucide-react';

const severityConfig = {
  high: { variant: 'destructive', label: 'High', icon: AlertTriangle },
  medium: { variant: 'warning', label: 'Medium', icon: AlertCircle },
  low: { variant: 'info', label: 'Low', icon: Info },
};

export function SeverityBadge({ severity }) {
  const config = severityConfig[severity] || severityConfig.low;
  const Icon = config.icon;
  
  return (
    <Badge variant={config.variant} className="gap-1">
      <Icon className="h-3 w-3" />
      {config.label}
    </Badge>
  );
}
