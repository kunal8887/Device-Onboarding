import { useState, useEffect } from 'react';
import { Outlet, NavLink, useLocation } from 'react-router-dom';
import { LayoutDashboard, Upload, Cpu, ChevronLeft, ChevronRight } from 'lucide-react';

function MainLayout() {
  const location = useLocation();
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    const saved = localStorage.getItem('theme');
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  });

  const [isCollapsed, setIsCollapsed] = useState<boolean>(() => {
    return localStorage.getItem('sidebar-collapsed') === 'true';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('sidebar-collapsed', String(isCollapsed));
  }, [isCollapsed]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  const navItems = [
    { to: '/', icon: <LayoutDashboard />, label: 'Dashboard' },
    { to: '/upload', icon: <Upload />, label: 'Upload CSV' },
    { to: '/devices', icon: <Cpu />, label: 'Devices' },
  ];

  return (
    <div className="app-layout">
      <aside className={`sidebar ${isCollapsed ? 'collapsed' : ''}`} role="navigation" aria-label="Main navigation">
        <div className="sidebar-header">
          <div className="sidebar-logo-container">
            <div className="sidebar-logo">
              <div className="sidebar-logo-icon" style={{ background: 'transparent', boxShadow: 'none', width: 'auto', height: 'auto', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className="glowing-liquid-logo">
                  <defs>
                    <linearGradient id="liquid-chrome-grad" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#00f2fe" />
                      <stop offset="45%" stopColor="#9d4edd" />
                      <stop offset="75%" stopColor="#d946ef" />
                      <stop offset="100%" stopColor="#ff9e00" />
                    </linearGradient>
                  </defs>
                  <path d="M12 2C6.48 2 2 6.48 2 12C2 14.52 2.93 16.82 4.46 18.59C5.39 19.67 6.94 18.79 6.94 17.35C6.94 14.39 9.21 12 12 12C14.79 12 17.06 9.61 17.06 6.65C17.06 5.21 18.61 4.33 19.54 5.41C21.07 7.18 22 9.48 22 12C22 17.52 17.52 22 12 22C9.48 22 7.18 21.07 5.41 19.54C4.33 18.61 5.21 17.06 6.65 17.06C9.61 17.06 12 14.79 12 12C12 9.21 14.39 6.94 17.18 6.94C18.62 6.94 19.5 5.39 18.57 4.46C16.8 2.93 14.5 2 12 2Z" fill="url(#liquid-chrome-grad)" />
                </svg>
              </div>
              <div className="sidebar-logo-info">
                <div className="sidebar-logo-text">DeviceHub</div>
                <div className="sidebar-logo-sub">Onboarding Platform</div>
              </div>
            </div>
            <button 
              className="sidebar-collapse-toggle" 
              onClick={() => setIsCollapsed(!isCollapsed)}
              aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
            </button>
          </div>
        </div>
        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `nav-link ${isActive ? 'active' : ''}`
              }
              title={isCollapsed ? item.label : undefined}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="theme-toggle-container">
            <span className="theme-toggle-label">
              {theme === 'dark' ? 'Dark Mode' : 'Light Mode'}
            </span>
            <button 
              className={`theme-toggle-switch ${theme}`} 
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              <div className="theme-toggle-track">
                <span className="theme-icon sun" role="img" aria-label="Sun">☀️</span>
                <span className="theme-icon moon" role="img" aria-label="Moon">🌙</span>
                <div className="theme-toggle-knob">
                  <div className="knob-inner" />
                </div>
              </div>
            </button>
          </div>
        </div>
      </aside>
      <main className={`main-content ${isCollapsed ? 'collapsed-layout' : ''}`} role="main">
        <Outlet />
      </main>
    </div>
  );
}

export default MainLayout;
