/** Wire types: the JSON the FastAPI backend returns (camelCase). */

export type SubjectDTO = { name: string; role: 'Can teach' | 'Want to learn'; level: string }

export type ProfileDTO = {
  id: string
  name: string
  photo: string | null
  school: string
  course: string
  year: string
  bio: string
  subjects: SubjectDTO[]
  availability: string[]
  language: string
  slot: string
  format: string
  visibility: string
  programme: string | null
  role: 'student' | 'admin'
  setup: boolean
}

export type AccountDTO = ProfileDTO & {
  email: string
  saved: string[]
  blocked: { id: string; name: string }[]
}

export type MatchDTO = {
  score: number
  reasons: string[]
  teachesWhatIWant: string[]
  iTeachWhatTheyWant: string[]
  mutual: boolean
  breakdown: Record<string, number | boolean | string[]>
}

export type ConnectionDTO = {
  id: string
  status: string
  direction: 'outgoing' | 'incoming'
}

export type PeerDTO = {
  profile: ProfileDTO
  match: MatchDTO
  connection: ConnectionDTO | null
}

export type RequestDTO = {
  id: string
  peer: string
  peerName: string
  sender: 'me' | 'peer'
  status: 'Pending' | 'Accepted' | 'Declined' | 'Cancelled' | 'Expired'
  subject: string
  text: string
  date: string
  owner: string
  programme: string | null
}

export type MessageDTO = {
  id?: string
  peer: string
  owner: string
  fromMe: boolean
  text: string
  time: string
  createdAt: string
}

export type ConversationDTO = {
  id: string
  peer: string
  peerName: string
  unread: number
  lastMessage: string | null
  lastMessageAt: string | null
}

export type AssessmentDTO = {
  status: 'Eligible' | 'Ineligible' | 'Needs information'
  reason: string
  requirements?: { key: string; label: string; status: string; detail: string }[]
  missing?: string[]
  met?: string[]
  unmet?: string[]
  unknown?: string[]
  ruleText?: string
  sourceUrl?: string
  academicYear?: string
}

export type FitDTO = {
  score: number
  reasons: string[]
  breakdown: Record<string, number>
}

export type RecordDTO = {
  id: string
  kind: string
  name: string
  location: string
  type: string
  affiliation: string
  website: string
  institution: string
  institutionName?: string
  institutionStatus?: string
  level: string
  duration: string
  qualification: string
  subjects: string
  marks: string
  exam: string
  source: string
  url: string
  year: string
  status: string
  verified: string
  expiry: string
  description: string
  district?: string
  shortName?: string
  established?: number | null
  programmes?: number | null
  field?: string
  mode?: string
  fee?: number | string | null
  feePeriod?: string
  feeNotes?: string
  seats?: number | null
  ruleText?: string
  ruleVerified?: boolean
  assessment?: AssessmentDTO
  fit?: FitDTO
}

export type ReportDTO = {
  id: string
  peer: string
  peerName: string
  reporter?: string
  category: string
  context: string
  text: string
  date: string
  notes: string
  status: 'Pending' | 'In Review' | 'Resolved' | 'Dismissed'
  history: string[]
}

export type StatsDTO = {
  students: number
  admins: number
  restricted: number
  verified_institutions: number
  pending_institutions: number
  verified_programmes: number
  pending_programmes: number
  expired_programmes: number
  sources: number
  pending_reports: number
  in_review_reports: number
  accepted_connections: number
  messages: number
}

export type SnapshotDTO = {
  account: AccountDTO
  academic: {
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
  peers: PeerDTO[]
  requests: RequestDTO[]
  conversations: ConversationDTO[]
  messages: MessageDTO[]
  reports: ReportDTO[]
  records: RecordDTO[]
  restricted: string[]
  subjects: string[]
  stats: StatsDTO | null
  unread: number
  coldStart: boolean
}

export type TokensDTO = { accessToken: string; refreshToken: string; expiresIn?: number }
