import { type Academic, type Profile, type RecordEntry, visibility } from '../model'
export function match(me: Profile, peer: Profile) {
  const shares = (a: Profile, b: Profile) =>
    a.subjects.filter(
      (s) =>
        s.role === 'Can teach' &&
        b.subjects.some(
          (t) => t.role === 'Want to learn' && t.name.toLowerCase() === s.name.toLowerCase(),
        ),
    )
  const teaches = shares(peer, me),
    learns = shares(me, peer)
  const time = me.slot && me.slot === peer.slot ? peer.slot : ''
  const mutual = !!(teaches.length && learns.length)
  const reasons = [
    teaches.length &&
      peer.name + ' teaches ' + teaches.map((s) => s.name + ' (' + s.level + ')').join(', '),
    learns.length && 'You can help with ' + learns.map((s) => s.name).join(', '),
    time && 'Shared availability — ' + time,
    me.language === peer.language && 'Both speak ' + peer.language,
  ]
    .filter(Boolean)
    .join('. ')
  const rank =
    Number(mutual) * 4 +
    Number(!!time) * 2 +
    Number(me.language === peer.language) +
    Number(me.format === peer.format)
  return { teaches, learns, time, mutual, reasons, rank }
}
export const discoverable = (me: Profile, p: Profile) =>
  p.visibility === visibility[0] ||
  (p.visibility === visibility[1] &&
    !!me.school.trim() &&
    p.school.trim().toLowerCase() === me.school.trim().toLowerCase())
export const live = (r: RecordEntry) => r.status === 'Verified'
export const institution = (records: RecordEntry[], r: RecordEntry) =>
  records.find((i) => i.id === r.institution)
export const available = (records: RecordEntry[], r: RecordEntry) =>
  live(r) && (!r.institution || records.some((i) => i.id === r.institution && live(i)))
export function assess(r: RecordEntry, a: Academic) {
  const missing: string[] = [],
    failed: string[] = [],
    met: string[] = []
  function check(label: string, value: string, pass: boolean) {
    if (!value.trim()) missing.push(label)
    else if (pass) met.push(label)
    else failed.push(label)
  }
  check('Qualification', a.qualification, a.qualification === r.qualification)
  check('Marks', a.marks, Number(a.marks) >= Number(r.marks))
  const subjects = a.subjects
    .toLowerCase()
    .split(',')
    .map((s) => s.trim())
  check(
    'Subjects',
    a.subjects,
    r.subjects.split(',').every((s) => subjects.includes(s.trim().toLowerCase())),
  )
  if (r.exam)
    check('Entrance exam', a.exam, a.exam.trim().toLowerCase() === r.exam.trim().toLowerCase())
  const status = failed.length ? 'Ineligible' : missing.length ? 'Needs information' : 'Eligible'
  const fit = [
    a.level === r.level && r.level,
    a.district && r.location.includes(a.district) && a.district,
    a.type === r.type && r.type,
    a.course && r.name.toLowerCase().includes(a.course.toLowerCase()) && a.course,
    a.interest && r.description.toLowerCase().includes(a.interest.toLowerCase()) && a.interest,
  ].filter(Boolean)
  const reason = failed.length
    ? 'Requirements unmet — ' + failed.join(', ')
    : missing.length
      ? 'Missing — ' + missing.join(', ')
      : 'Meets ' +
        met.join(', ') +
        '.' +
        (fit.length ? ' Matches your preferences for ' + fit.join(', ') + '.' : '')
  return { status, reason, fit }
}
