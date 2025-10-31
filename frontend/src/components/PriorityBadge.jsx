import { Badge } from './ui/Badge';
import { ArrowUp, ArrowRight, ArrowDown } from 'lucide-react';

const priorityConfig = {
  high: { variant: 'destructive', label: 'High', icon: ArrowUp },
  medium: { variant: 'warning', label: 'Medium', icon: ArrowRight },
  low: { variant: 'secondary', label: 'Low', icon: ArrowDown },
};

export function PriorityBadge({ priority }) {
  const config = priorityConfig[priority] || priorityConfig.low;
  const Icon = config.icon;
  
  return (
    <Badge variant={config.variant} className="gap-1">
      <Icon className="h-3 w-3" />
      {config.label}
    </Badge>
  );
}
