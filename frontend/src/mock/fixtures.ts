import {
  blankRecord,
  emptyAcademic,
  formats,
  qualifications,
  slots,
  streams,
  studyLevels,
  types,
  visibility,
  today,
  type Account,
  type Profile,
  type Data,
  type RecordEntry,
  type Subject,
  type Status,
} from '../model'
export const demoPassword = 'DemoPass1'
export const demoAcademic = {
  ...emptyAcademic,
  qualification: qualifications[0],
  stream: streams[0],
  marks: '88',
  subjects: 'Mathematics, Computer Science, Physics',
  level: studyLevels[0],
  course: 'Computer Science',
  district: 'North West',
}
export const sampleSubjects = [
  'Python Basics',
  'Data Structures',
  'Linear Algebra',
  'Discrete Mathematics',
  'Calculus II',
  'Statistics',
  'Organic Chemistry',
]
function profile(
  id: string,
  name: string,
  course: string,
  teach: string[],
  learn: string[],
  slot: string,
  bio: string,
  school = 'Manchester Bridge University',
): Profile {
  const subjects: Subject[] = [
    ...teach.map((name, i) => ({
      name,
      role: 'Can teach' as const,
      level: i ? 'Intermediate' : 'Advanced',
    })),
    ...learn.map((name, i) => ({
      name,
      role: 'Want to learn' as const,
      level: i ? 'Intermediate' : 'Beginner',
    })),
  ]
  return {
    id,
    name,
    course,
    school,
    year: 'Year 3',
    bio,
    subjects,
    slot,
    language: 'English',
    format: formats[0],
    visibility: visibility[0],
    photo: id,
  }
}
export const peers = [
  {
    ...profile(
      'maya',
      'Maya Lin',
      'BSc Mathematics',
      ['Linear Algebra', 'Calculus II', 'Statistics'],
      ['Python Basics', 'Data Structures'],
      slots[0],
      'Third-year mathematics student who enjoys breaking down linear algebra proofs and calculus problem sets. I am currently building my programming skills in Python for numerical analysis coursework.',
    ),
    programme: 'math',
  },
  {
    ...profile(
      'daniel',
      'Daniel Okafor',
      'BSc Computer Science',
      ['Discrete Mathematics'],
      ['Data Structures'],
      slots[0],
      'I enjoy graph theory and want to practise implementing trees in Python.',
      'Leeds Valley College',
    ),
    programme: 'cs',
  },
  {
    ...profile(
      'sofia',
      'Sofia Rossi',
      'BSc Physics',
      ['Linear Algebra'],
      ['Python Basics'],
      slots[3],
      'I use matrices to model motion and would love to work on simulations.',
      'Sheffield Grove University',
    ),
    programme: 'cs',
  },
  profile(
    'liam',
    'Liam Patel',
    'BSc Mathematics',
    ['Calculus II'],
    ['Python Basics'],
    slots[1],
    'I like working through integration exercises with a study partner.',
  ),
  {
    ...profile(
      'nina',
      'Nina Shah',
      'BSc Computing',
      ['Python Basics'],
      ['Linear Algebra'],
      slots[2],
      'I can help with programming exercises and want to study matrix operations.',
    ),
    photo: undefined,
  },
  {
    ...profile(
      'ria',
      'Ria Nair',
      'BSc Computing',
      ['Discrete Mathematics'],
      ['Python Basics'],
      slots[0],
      'I enjoy finding simple ways to explain set theory and logic.',
    ),
    photo: undefined,
    programme: 'cs',
  },
]
export function account(id: string, name: string, email: string): Account {
  return {
    id,
    name,
    email,
    role: 'student',
    school: '',
    course: '',
    year: '',
    bio: '',
    subjects: [],
    slot: '',
    language: 'English',
    format: formats[0],
    visibility: visibility[0],
    saved: [],
    blocked: [],
    setup: false,
  }
}
function institution(
  id: string,
  name: string,
  location: string,
  status: Status = 'Verified',
): RecordEntry {
  return {
    ...blankRecord('Institutions'),
    id,
    name,
    location,
    status,
    affiliation: 'Demo higher education network',
    website: 'https://' + id + '.example.org',
    source: 'Sample prospectus',
    url: 'https://' + id + '.example.org/prospectus',
    verified: status === 'Verified' ? today() : '',
    expiry: '2030-12-31',
    description:
      'A fictional teaching institution offering programmes in science, mathematics and computing.',
  }
}
const schools = [
  institution('bridge', 'Manchester Bridge University', 'Manchester, North West'),
  institution('river', 'Liverpool Riverside College', 'Liverpool, North West'),
  institution('lanc', 'Lancaster Hill University', 'Lancaster, North West'),
  institution('leeds', 'Leeds Valley College', 'Leeds, Yorkshire', 'Pending Review'),
  institution('salford', 'Salford Grove College', 'Salford, North West', 'Expired'),
]
function programme(
  id: string,
  school: number,
  name: string,
  subjects: string,
  marks: string,
  extra: Partial<RecordEntry> = {},
): RecordEntry {
  const parent = schools[school]
  return {
    ...parent,
    id,
    kind: 'Programmes and Offerings',
    institution: parent.id,
    name,
    subjects,
    marks,
    duration: '3 years full-time',
    description:
      'Explore theoretical foundations, practical problem solving and a final-year project.',
    ...extra,
  }
}
const records = [
  ...schools,
  programme('cs', 0, 'BSc (Hons) Computer Science', 'Mathematics, Computer Science', '85', {
    description:
      'Covers algorithms, software engineering, computer systems architecture and discrete mathematics, with optional modules in distributed systems and machine learning.',
  }),
  programme('software', 1, 'BSc Software Engineering', 'Computer Science', '75'),
  programme('math', 0, 'BSc (Hons) Mathematics', 'Mathematics', '80'),
  programme('data', 0, 'MSc Data Science', 'Statistics', '70', {
    level: studyLevels[2],
    qualification: qualifications[4],
    duration: '1 year full-time',
  }),
  programme('meng', 2, 'MEng Computer Science & Mathematics', 'Mathematics', '85', {
    level: studyLevels[1],
    duration: '4 years full-time',
    exam: 'Entrance assessment',
  }),
  programme('ai', 2, 'BSc Applied Computing', 'Mathematics', '80', {
    status: 'Pending Review',
    verified: '',
  }),
  programme('stats', 1, 'BSc Applied Statistics', 'Statistics', '75', {
    status: 'Draft',
    verified: '',
  }),
  programme('old', 4, 'BSc Applied Data Science', 'Mathematics', '70', {
    status: 'Expired',
    year: '2025–26',
  }),
  {
    ...schools[0],
    id: 'source',
    kind: 'Information Sources' as const,
    name: 'Sample prospectus',
    type: types[0],
  },
]
export function seed(): Data {
  const alex = {
    ...account('alex', 'Alex Chen', 'student@example.test'),
    ...profile(
      'alex',
      'Alex Chen',
      'BSc Computer Science',
      ['Python Basics', 'Data Structures'],
      ['Linear Algebra', 'Discrete Mathematics'],
      slots[0],
      'Second-year computer science student focusing on algorithms and software engineering. Happy to help peers with Python fundamentals and data structures in exchange for linear algebra study sessions.',
    ),
    year: 'Year 2',
    setup: true,
  }
  return {
    accounts: [
      alex,
      { ...account('admin', 'Demo administrator', 'admin@example.test'), role: 'admin' },
    ],
    session: '',
    records,
    restricted: [],
    requests: [
      {
        id: 'one',
        peer: 'maya',
        sender: 'peer',
        status: 'Pending',
        subject: 'Linear Algebra ↔ Python Basics',
        text: 'Hi Alex, I can help with your Linear Algebra problem sets on Tuesday evenings if we can spend 30 minutes on Python basics.',
        date: today(),
        owner: 'alex',
      },
      {
        id: 'two',
        peer: 'daniel',
        sender: 'peer',
        status: 'Accepted',
        subject: 'Discrete Mathematics',
        text: 'Would love to swap notes on graph theory and trees ahead of January exams.',
        date: today(),
        owner: 'alex',
      },
      {
        id: 'three',
        peer: 'sofia',
        sender: 'peer',
        status: 'Declined',
        subject: 'Applied Statistics',
        text: 'Looking for a Friday afternoon partner for statistics revision.',
        date: '2026-12-20',
        owner: 'alex',
      },
      {
        id: 'four',
        peer: 'liam',
        sender: 'peer',
        status: 'Expired',
        subject: 'Calculus II',
        text: 'Could we review integration techniques before the November quiz?',
        date: '2026-11-30',
        owner: 'alex',
      },
    ],
    messages: [
      {
        peer: 'daniel',
        owner: 'alex',
        fromMe: false,
        text: 'Hi Alex! Thanks for accepting my request. Are you free this Thursday evening to go over spanning trees and Dijkstra’s algorithm?',
        time: '10:15 AM',
        createdAt: '2026-11-25T01:00:00+05:30',
      },
      {
        peer: 'daniel',
        owner: 'alex',
        fromMe: true,
        text: 'Hi Daniel, yes! Thursday at 18:00 works well for me. I can also bring my Python implementation notes for Data Structures.',
        time: '10:28 AM',
        createdAt: '2026-11-25T02:00:00+05:30',
      },
      {
        peer: 'daniel',
        owner: 'alex',
        fromMe: false,
        text: 'Sounds good — let’s meet Thursday at 18:00 to review graph trees.',
        time: '10:42 AM',
        createdAt: '2026-11-25T03:00:00+05:30',
      },
    ],
    reports: [
      {
        id: '1042',
        peer: 'liam',
        category: 'Commercial spam',
        context: 'Peer Messages',
        text: 'Student sent repeated promotional links for a paid essay-writing service immediately after connection acceptance.',
        date: today(),
        notes: '',
        status: 'Pending',
        history: ['Report submitted', 'Assigned to moderation queue'],
      },
      {
        id: '1041',
        peer: 'sofia',
        category: 'Inaccurate profile',
        context: 'Peer Profile',
        text: 'The institution listed on this profile appears to be incorrect.',
        date: today(),
        notes: '',
        status: 'In Review',
        history: ['Report submitted', 'Review started'],
      },
    ],
  }
}
