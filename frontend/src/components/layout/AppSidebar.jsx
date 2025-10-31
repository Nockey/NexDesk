import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Ticket, 
  UserCheck, 
  Inbox, 
  ClipboardList,
  BarChart3,
  Users
} from 'lucide-react';
import { useAuth } from '../../lib/auth-context';
import { cn } from '../../lib/utils';

export function AppSidebar() {
  const { user } = useAuth();

  const getNavItems = () => {
    const role = user?.role;

    const commonItems = [
      { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    ];

    const roleSpecificItems = {
      customer: [
        { to: '/tickets/my', icon: Ticket, label: 'My Tickets' },
        { to: '/tickets/create', icon: ClipboardList, label: 'Create Ticket' },
      ],
      agent: [
        { to: '/tickets/unassigned', icon: Inbox, label: 'Unassigned Queue' },
        { to: '/tickets/all', icon: Ticket, label: 'All Tickets' },
        { to: '/tickets/create', icon: ClipboardList, label: 'Create Ticket' },
      ],
      engineer: [
        { to: '/tickets/my-assigned', icon: UserCheck, label: 'My Assigned' },
        { to: '/tickets/all', icon: Ticket, label: 'All Tickets' },
      ],
      manager: [
        { to: '/analytics', icon: BarChart3, label: 'Analytics' },
        { to: '/tickets/unassigned', icon: Inbox, label: 'Unassigned Queue' },
        { to: '/tickets/all', icon: Ticket, label: 'All Tickets' },
        { to: '/team', icon: Users, label: 'Team Performance' },
      ],
    };

    return [...commonItems, ...(roleSpecificItems[role] || [])];
  };

  const navItems = getNavItems();

  return (
    <aside className="w-64 border-r bg-card">
      <nav className="space-y-1 p-4">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary text-primary-foreground'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
              )
            }
          >
            <item.icon className="h-5 w-5" />
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
