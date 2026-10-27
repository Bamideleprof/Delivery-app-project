import { Sun, Moon, Monitor } from 'lucide-react';
import { useTheme, type Theme } from '@/context/ThemeContext';
import { Button } from '@/components/ui/Button';

const modes: Theme[] = ['light', 'dark', 'system'];

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();

  const cycleTheme = () => {
    const nextIndex = (modes.indexOf(theme) + 1) % modes.length;
    setTheme(modes[nextIndex]);
  };

  const getIcon = () => {
    if (theme === 'light') return <Sun className="w-4 h-4" />;
    if (theme === 'dark') return <Moon className="w-4 h-4" />;
    return <Monitor className="w-4 h-4" />;
  };

  const getLabel = () => {
    if (theme === 'light') return 'Light Mode';
    if (theme === 'dark') return 'Dark Mode';
    return 'System Theme';
  };

  return (
    <Button 
      variant="ghost" 
      size="sm" 
      onClick={cycleTheme} 
      className="w-9 h-9 p-0 rounded-full bg-gray-100 dark:bg-zinc-800"
      title={`Current: ${getLabel()}. Click to change.`}
    >
      {getIcon()}
    </Button>
  );
}