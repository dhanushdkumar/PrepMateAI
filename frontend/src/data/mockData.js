export const DEFAULT_PROFILE = {
  fullName: 'Aarav Sharma',
  email: 'aarav.sharma@student.edu',
  college: 'National Institute of Technology',
  degree: 'B.Tech',
  department: 'Computer Science & Engineering',
  graduationYear: '2027',
  careerGoal: 'Full-Stack Software Engineer at a Product Company',
  dailyStudyHours: '3',
  preferredLanguage: 'Java',
};

export const DEFAULT_SETTINGS = {
  notifications: {
    dailyReminders: true,
    streakAlerts: true,
    weeklySummary: false,
  },
  chat: {
    showTimestamps: true,
    showSuggestions: true,
    autoScroll: true,
  },
};

export const INITIAL_NOTIFICATIONS = [
  {
    id: 'notif-1',
    title: 'Today’s Java task ready',
    description: 'Complete "Java Collections & Streams Drill" (45 mins).',
    time: '15m ago',
    read: false,
    targetPath: '/learning-plans',
  },
  {
    id: 'notif-2',
    title: '12-Day Learning Streak',
    description: 'You stayed consistent for 12 days in a row. Keep going!',
    time: '2h ago',
    read: false,
    targetPath: '/progress',
  },
  {
    id: 'notif-3',
    title: 'Sample Data Mode Active',
    description: 'AI responses and analytics use preview sample data in Milestone 2.',
    time: '1d ago',
    read: true,
    targetPath: '/assistant',
  },
];

export const ROADMAP_PHASES = [
  {
    id: 'phase-1',
    phase: 'Phase 1',
    title: 'Core Programming & OOP Foundations',
    timeframe: 'Weeks 1–2',
    goal: 'Master Java fundamentals, memory model, and clean OOP design.',
  },
  {
    id: 'phase-2',
    phase: 'Phase 2',
    title: 'Data Structures & Problem Solving',
    timeframe: 'Weeks 3–5',
    goal: 'Build fluency across arrays, trees, graphs, and sliding window patterns.',
  },
  {
    id: 'phase-3',
    phase: 'Phase 3',
    title: 'SQL, DBMS & Quantitative Aptitude',
    timeframe: 'Weeks 6–7',
    goal: 'Ace online assessments with fast aptitude solving and complex SQL joins.',
  },
  {
    id: 'phase-4',
    phase: 'Phase 4',
    title: 'Interview Readiness & Communication',
    timeframe: 'Week 8',
    goal: 'Practice STAR behavioral answers and structured technical explanations.',
  },
];

export const INITIAL_TASKS = [
  {
    id: 'task-1',
    title: 'Java Collections & Streams Drill',
    subject: 'Java',
    durationMinutes: 45,
    difficulty: 'Medium',
    priority: 'High',
    status: 'in-progress',
    phaseId: 'phase-1',
    isToday: true,
    description:
      'Practice HashMap internals, Comparable vs Comparator, and stream pipelines for filtering and grouping objects.',
    subtopics: ['HashMap collision handling', 'Stream map/filter/collect', 'Custom Comparator'],
  },
  {
    id: 'task-2',
    title: 'Sliding Window & Two-Pointer Patterns',
    subject: 'Data Structures',
    durationMinutes: 60,
    difficulty: 'Medium',
    priority: 'High',
    status: 'pending',
    phaseId: 'phase-2',
    isToday: true,
    description:
      'Solve 4 curated medium problems covering variable-size windows and sorted-array two pointers.',
    subtopics: ['Longest substring without repeat', 'Minimum window subarray', '3Sum optimization'],
  },
  {
    id: 'task-3',
    title: 'SQL Window Functions & Self Joins',
    subject: 'SQL',
    durationMinutes: 35,
    difficulty: 'Medium',
    priority: 'Medium',
    status: 'completed',
    phaseId: 'phase-3',
    isToday: true,
    description:
      'Write analytical queries using ROW_NUMBER, RANK, DENSE_RANK, and employee-manager self joins.',
    subtopics: ['Nth highest salary', 'Department top-3 earners', 'Running totals with OVER()'],
  },
  {
    id: 'task-4',
    title: 'Time, Speed & Probability Speed Set',
    subject: 'Aptitude',
    durationMinutes: 30,
    difficulty: 'Easy',
    priority: 'Medium',
    status: 'pending',
    phaseId: 'phase-3',
    isToday: true,
    description:
      'Timed 20-question drill focused on relative speed, conditional probability, and elimination shortcuts.',
    subtopics: ['Relative velocity', 'Bayes intuition', 'Ratio shortcuts'],
  },
  {
    id: 'task-5',
    title: 'STAR Behavioral Answer Framing',
    subject: 'Communication Skills',
    durationMinutes: 25,
    difficulty: 'Easy',
    priority: 'Low',
    status: 'completed',
    phaseId: 'phase-4',
    isToday: false,
    description:
      'Draft 3 concise stories covering conflict resolution, ownership under deadlines, and debugging leadership.',
    subtopics: ['Situation & Task clarity', 'Quantified impact', '60-second pitch polish'],
  },
  {
    id: 'task-6',
    title: 'JVM Memory, GC & Multithreading Basics',
    subject: 'Java',
    durationMinutes: 50,
    difficulty: 'Hard',
    priority: 'High',
    status: 'completed',
    phaseId: 'phase-1',
    isToday: false,
    description:
      'Review heap vs stack allocation, synchronized blocks, volatile visibility, and ExecutorService pools.',
    subtopics: ['Thread lifecycle', 'CompletableFuture', 'Deadlock prevention'],
  },
  {
    id: 'task-7',
    title: 'Binary Trees & BFS/DFS Traversals',
    subject: 'Data Structures',
    durationMinutes: 55,
    difficulty: 'Hard',
    priority: 'High',
    status: 'pending',
    phaseId: 'phase-2',
    isToday: false,
    description:
      'Implement iterative and recursive traversals, level-order BFS, and lowest common ancestor.',
    subtopics: ['Tree diameter', 'Level-order queue', 'LCA recursion'],
  },
  {
    id: 'task-8',
    title: 'Database Normalization & Indexing',
    subject: 'SQL',
    durationMinutes: 40,
    difficulty: 'Easy',
    priority: 'Medium',
    status: 'completed',
    phaseId: 'phase-3',
    isToday: false,
    description:
      'Understand 1NF to BCNF trade-offs, B-Tree index selectivity, and EXPLAIN query plans.',
    subtopics: ['Composite index ordering', 'Covering indexes', 'ACID isolation levels'],
  },
  {
    id: 'task-9',
    title: 'Permutations & Logical Syllogisms',
    subject: 'Aptitude',
    durationMinutes: 30,
    difficulty: 'Medium',
    priority: 'Low',
    status: 'completed',
    phaseId: 'phase-3',
    isToday: false,
    description:
      'Practice circular permutations, combinatorics edge cases, and Venn-diagram syllogisms.',
    subtopics: ['Selection with constraints', 'Venn logic', 'Data sufficiency'],
  },
  {
    id: 'task-10',
    title: 'Whiteboard Problem Walkthrough Practice',
    subject: 'Communication Skills',
    durationMinutes: 35,
    difficulty: 'Medium',
    priority: 'Medium',
    status: 'in-progress',
    phaseId: 'phase-4',
    isToday: false,
    description:
      'Verbalize brute-force to optimal trade-offs and time/space complexity clearly during coding rounds.',
    subtopics: ['Clarifying constraints', 'Dry-running edge cases', 'Complexity justification'],
  },
];

export const SUBJECT_CATEGORIES = [
  'All',
  'Java',
  'Data Structures',
  'SQL',
  'Aptitude',
  'Communication Skills',
];

export const WEEKLY_STUDY_HOURS = [
  { label: 'Mon', value: 2.5, target: 3 },
  { label: 'Tue', value: 3.2, target: 3 },
  { label: 'Wed', value: 2.0, target: 3 },
  { label: 'Thu', value: 3.5, target: 3 },
  { label: 'Fri', value: 2.8, target: 3 },
  { label: 'Sat', value: 4.1, target: 3 },
  { label: 'Sun', value: 2.4, target: 3 },
];

export const SUBJECT_BASE_PROFICIENCY = {
  Java: 78,
  'Data Structures': 64,
  SQL: 82,
  Aptitude: 71,
  'Communication Skills': 85,
};

export const PERFORMANCE_HISTORY = [
  { label: 'Wk 1', score: 58, date: 'Nov 02', focus: 'Java OOP & Basics', tasksDone: 5 },
  { label: 'Wk 2', score: 65, date: 'Nov 09', focus: 'Arrays & Strings', tasksDone: 7 },
  { label: 'Wk 3', score: 71, date: 'Nov 16', focus: 'SQL Queries & Joins', tasksDone: 8 },
  { label: 'Wk 4', score: 74, date: 'Nov 23', focus: 'Aptitude Speed Drills', tasksDone: 9 },
  { label: 'Wk 5', score: 80, date: 'Nov 30', focus: 'Trees & Mock Prep', tasksDone: 11 },
  { label: 'Wk 6', score: 84, date: 'Dec 07', focus: 'Mixed Placement Sprint', tasksDone: 12 },
];

export const STREAK_DAYS = [
  { day: 'M', active: true },
  { day: 'T', active: true },
  { day: 'W', active: true },
  { day: 'T', active: true },
  { day: 'F', active: true },
  { day: 'S', active: true },
  { day: 'S', active: true },
  { day: 'M', active: true },
  { day: 'T', active: true },
  { day: 'W', active: true },
  { day: 'T', active: true },
  { day: 'F', active: true },
  { day: 'S', active: false },
  { day: 'S', active: false },
];
