export const levels = ['Beginner', 'Intermediate', 'Advanced']
export const languages = ['English', 'Spanish', 'French', 'German', 'Mandarin']
export const formats = ['Online or campus library', 'Online only', 'In-person on campus']
export const slots = [
  'Weekday evenings',
  'Weekday mornings',
  'Weekend afternoons',
  'Saturday mornings',
  'Flexible schedule',
]
export const visibility = ['All students', 'My university only', 'Hidden from peer search']
export const studyLevels = ['Undergraduate', 'Integrated Masters', 'Postgraduate', 'Diploma']
export const types = [
  'Public university',
  'Deemed university',
  'Autonomous college',
  'Affiliated college',
  'Polytechnic / Institute',
]
export const qualifications = [
  'A-Levels / Upper Secondary',
  'International Baccalaureate',
  'Higher Secondary Certificate (10+2)',
  'BTEC Level 3',
  'Bachelor’s degree',
]
export const streams = ['Science & Mathematics', 'Commerce & Economics', 'Humanities & Arts']
export const statuses = ['Draft', 'Pending Review', 'Verified', 'Expired'] as const
export const kinds = ['Institutions', 'Programmes and Offerings', 'Information Sources'] as const
export type Kind = (typeof kinds)[number]
export type Status = (typeof statuses)[number]
export type Subject = { name: string; role: 'Can teach' | 'Want to learn'; level: string }
export type ServerMatch = {
  score: number
  reasons: string[]
  teachesWhatIWant: string[]
  iTeachWhatTheyWant: string[]
  mutual: boolean
}

export type ServerAssessment = {
  status: 'Eligible' | 'Ineligible' | 'Needs information'
  reason: string
  ruleText?: string
  sourceUrl?: string
  academicYear?: string
}

export type Profile = {
  match?: ServerMatch
  id: string
  name: string
  photo?: string
  school: string
  course: string
  year: string
  bio: string
  subjects: Subject[]
  language: string
  slot: string
  format: string
  visibility: string
  programme?: string
}
export type Account = Profile & {
  email: string
  role: 'student' | 'admin'
  saved: string[]
  blocked: { id: string; name: string }[]
  setup: boolean
}
export type Request = {
  id: string
  peer: string
  sender: 'me' | 'peer'
  status: 'Pending' | 'Accepted' | 'Declined' | 'Cancelled' | 'Expired'
  subject: string
  text: string
  date: string
  owner: string
  programme?: string
}
export type Message = {
  id?: string
  peer: string
  owner: string
  fromMe: boolean
  text: string
  time: string
  createdAt: string
}
export type Report = {
  id: string
  peer: string
  category: string
  context: string
  text: string
  date: string
  notes: string
  status: 'Pending' | 'In Review' | 'Resolved' | 'Dismissed'
  history: string[]
}
export type RecordEntry = {
  assessment?: ServerAssessment
  fit?: { score: number; reasons: string[] }
  id: string
  kind: Kind
  name: string
  location: string
  type: string
  affiliation: string
  website: string
  institution: string
  level: string
  duration: string
  fee: number | null
  feePeriod: string
  feeNotes: string
  ruleText: string
  qualification: string
  subjects: string
  marks: string
  exam: string
  source: string
  url: string
  year: string
  status: Status
  verified: string
  expiry: string
  description: string
}
export type Academic = {
  qualification: string
  stream: string
  marks: string
  subjects: string
  exam: string
  level: string
  course: string
  interest: string
  district: string
  budget: string
  type: string
}
export type Data = {
  accounts: Account[]
  session: string
  requests: Request[]
  messages: Message[]
  reports: Report[]
  records: RecordEntry[]
  restricted: string[]
}
export const emptyAcademic: Academic = {
  qualification: '',
  stream: '',
  marks: '',
  subjects: '',
  exam: '',
  level: '',
  course: '',
  interest: '',
  district: '',
  budget: '',
  type: '',
}
export function blankRecord(kind: Kind): RecordEntry {
  return {
    id: '',
    kind,
    name: '',
    type: types[0],
    location: '',
    affiliation: '',
    website: '',
    institution: '',
    level: studyLevels[0],
    duration: '',
    fee: null,
    feePeriod: '',
    feeNotes: '',
    ruleText: '',
    qualification: qualifications[0],
    subjects: '',
    marks: '',
    exam: '',
    source: '',
    url: '',
    year: '2026–27',
    status: 'Draft',
    verified: '',
    expiry: '',
    description: '',
  }
}
export const feeLabel = (r: RecordEntry) =>
  r.fee === null
    ? 'Unknown'
    : '₹' + r.fee.toLocaleString('en-IN') + (r.feePeriod ? ' / ' + r.feePeriod : '')
export const annualFee = (r: RecordEntry) => {
  if (r.fee === null) return null
  const period = r.feePeriod.toLowerCase()
  if (period.includes('semester')) return r.fee * 2
  if (period.includes('month')) return r.fee * 12
  return r.fee
}
export const today = () => new Date().toISOString().slice(0, 10)
export const dateLabel = (value: string) =>
  new Date(value).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  })
export const firstName = (name: string) => name.split(' ')[0]
