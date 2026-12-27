# How to explain this project (for Komal's review)

## One-line summary
"Ye ek Virtual AI HR Recruiter prototype hai. HR plain language me requirement
likhta hai, system JD banata hai, resumes screen karke score aur reasons deta
hai, interview questions banata hai aur answers evaluate karta hai. Final
decision hamesha HR ka hota hai, AI sirf recommend karta hai."

## Architecture (30 seconds)
- Frontend ek single HTML page hai, 5 tabs = 5 modules, Tailwind se styling,
  vanilla JavaScript API calls karta hai.
- Backend FastAPI hai. Har module ke endpoints hain: /api/jobs, /api/candidates,
  /api/interviews, /api/admin.
- Database SQLite hai, 3 tables: jobs, candidates, interviews.
- AI logic alag file me hai: backend/ai_engine.py. Resume parsing
  backend/resume_parser.py me hai (pypdf se PDF text nikalta hai).

## Module by module
1. **AI HR Assistant** — HR ki sentence ko parse karte hain: number se openings,
   "need/hiring" ke baad wala hissa title, skill dictionary se skills,
   "X years" se experience, degree words se education. Phir structured JD
   banta hai aur jobs table me save hota hai.
2. **Resume Screening** — PDF upload hota hai, pypdf text nikalta hai, regex se
   email/phone, pehli line se naam, dictionary se skills, degree words se
   education. Phir score: skills 60 + experience 20 + education 20 = 100.
   70+ Shortlisted, 45-69 Under Review, 45 se kam Not Shortlisted.
   Reasons bhi dikhte hain — matched skills, missing skills — taaki score
   explainable ho, black box na ho.
3. **Candidate Dashboard** — saare candidates score ke order me, HR status
   change kar sakta hai.
4. **AI Interview** — JD ke skills se questions bante hain. Candidate text me
   answer deta hai. Evaluation: answers me kitne required skills cover hue
   (60 marks) + answer kitna detailed hai (40 marks). Strengths aur gaps
   report me aate hain. Face/accent/emotion bilkul use nahi hota — sirf
   job-related criteria, jaisa assignment me bola tha.
5. **Admin Dashboard** — total jobs, candidates, shortlisted counts,
   interviews, aur har candidate pe Approve/Reject — matlab AI recommendation
   ko human override kar sakta hai.

## AI kahan hai? (ye pakka puchega)
"Do layer hain. Agar OPENAI_API_KEY ya ANTHROPIC_API_KEY set ho, toh LLM JD
responsibilities aur interview questions ko better banata hai. Bina key ke
rule-based engine chalta hai — pattern matching aur skill dictionary. Maine
fallback isliye rakha taaki demo kabhi API ya internet pe depend na kare, aur
scoring hamesha explainable rahe. Production me main embeddings se semantic
skill matching aur LLM evaluation add karungi."

## Likely questions and answers
- **React kyun nahi?** "Assignment me suggested tha, lekin one-day prototype
  me maine build complexity avoid ki. Frontend alag folder me hai, API same
  rahegi, React pe migrate karna easy hai. Backend FastAPI suggested stack
  se hi hai."
- **Score fair hai?** "Score sirf job-related cheezon pe hai — skills,
  experience, education. Reasons visible hain, aur HR approve/reject kar
  sakta hai. Koi personal ya biased criteria nahi."
- **Resume galat parse ho toh?** "Heuristic parsing hai, limitation README me
  likhi hai. Scanned PDF ke liye OCR lagega, woh future work hai."
- **Database SQLite kyun?** "Prototype ke liye zero setup. Schema simple hai,
  PostgreSQL pe shift karna sirf connection change hai."
- **Scale kaise hoga?** "FastAPI async hai, database PostgreSQL, resume
  parsing background queue me, skill matching embeddings se, aur auth roles
  add honge."
- **Tumne khud kya banaya / AI tools use kiye?** Sach bolna: "AI tools use
  kiye hain jaise assignment me allowed tha, lekin architecture, scoring
  logic aur har module main samjha sakti hu" — phir upar wala flow bolna.

## Demo order (5 minute)
1. Assistant tab: professor wali example sentence daal ke JD banao.
2. Screening tab: apna resume upload karke score + reasons dikhao.
3. Candidates tab: status change karke dikhao.
4. Interview tab: questions generate karo, 1-2 answer likh ke report dikhao.
5. Admin tab: stats aur Approve/Reject dikhao.
