import {
  HiOutlineAcademicCap,
  HiOutlineChartBar,
  HiOutlineClipboardDocumentList,
  HiOutlineCog6Tooth,
  HiOutlineCpuChip,
  HiOutlineHome,
  HiOutlineSparkles,
  HiOutlineUserCircle,
} from 'react-icons/hi2';

export const NAVIGATION_SECTIONS = [
  {
    id: 'main',
    label: 'MAIN',
    items: [
      {
        id: 'dashboard',
        label: 'Dashboard',
        path: '/dashboard',
        icon: HiOutlineHome,
        description: 'Overview of daily goals, study hours, and learning progress',
      },
      {
        id: 'assistant',
        label: 'AI Assistant',
        path: '/assistant',
        icon: HiOutlineSparkles,
        description: 'Interactive placement preparation companion (Gemini AI)',
      },
      {
        id: 'quiz',
        label: 'Practice Quiz',
        path: '/quiz',
        icon: HiOutlineAcademicCap,
        description: 'Adaptive quizzes with backend scoring and topic mastery tracking',
      },
      {
        id: 'learning-plans',
        label: 'Learning Plans',
        path: '/learning-plans',
        icon: HiOutlineClipboardDocumentList,
        description: 'Structured placement roadmap, weekly goals, and daily tasks',
      },
      {
        id: 'progress',
        label: 'My Progress',
        path: '/progress',
        icon: HiOutlineChartBar,
        description: 'Subject analytics, study streaks, and performance history',
      },
    ],
  },
  {
    id: 'personal',
    label: 'PERSONAL',
    items: [
      {
        id: 'profile',
        label: 'My Profile',
        path: '/profile',
        icon: HiOutlineUserCircle,
        description: 'Academic details, career goals, and study preferences',
      },
      {
        id: 'memory',
        label: 'My Memory',
        path: '/memory',
        icon: HiOutlineCpuChip,
        description: 'Long-term learning memories, strengths, weaknesses, and preferences',
      },
      {
        id: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: HiOutlineCog6Tooth,
        description: 'Theme, notifications, chat experience, and account controls',
      },
    ],
  },
];

export const ALL_NAV_ITEMS = NAVIGATION_SECTIONS.flatMap((section) =>
  section.items.map((item) => ({ ...item, section: section.label }))
);

export function getRouteMetadata(pathname) {
  const match = ALL_NAV_ITEMS.find((item) => item.path === pathname);
  if (match) {
    return {
      title: match.label,
      section: match.section,
      description: match.description,
    };
  }
  return {
    title: 'PrepMate AI',
    section: 'WORKSPACE',
    description: 'Your Personal AI Placement Preparation Assistant',
  };
}
