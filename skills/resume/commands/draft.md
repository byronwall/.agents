# draft: write a new resume

Use this for a first resume, a rebuild, or a version for one job. If you do not have the facts, run [interview](interview.md) first.

Before writing, ask about every unsure fact that would change a line. Then write the page.

- Order: name and one contact line, a one-line summary that names the target job, most relevant experience, projects, education, volunteering, skills. Move education up when it is stronger than the work history.
- Company name first and strongest, then role, then dates at the right edge.
- Add one line on what a company does if a recruiter would not know it.
- One idea per bullet. Aim for one printed line, about 14 words. Start with a specific verb and vary the verbs.
- Say what was made or changed, then why it mattered or how large it was.
- Cut "responsible for", "various", "leveraged" and results that nobody can explain.
- One full page for most people. **Body text is 11 to 12 pt and margins are at least 0.75 in.** If it does not fit, cut the weakest line. Never shrink the text.
- If it falls short, ask another question. Do not pad.

## Make the file

Write `resume.json`, then run this from the skill folder. It needs `python-docx`.

```sh
python3 scripts/make_docx.py <folder>/resume.json <folder>/Firstname-Lastname-Resume.docx
```

```json
{
  "name": "Jordan Lee",
  "contact": "Dayton, OH | 555-0100 | jordan@example.com",
  "summary": "One line that names the target job",
  "sections": [
    { "title": "Experience", "items": [
      { "head": "Company", "role": "Role", "right": "May 2025 – Aug 2025",
        "note": "What the company does, if needed",
        "bullets": ["First bullet", "Second bullet"] }
    ] },
    { "title": "Skills", "items": [ { "note": "SolidWorks, Python" } ] }
  ]
}
```

The script writes the Word file at 12 pt with 0.75 in margins, and refuses less than 11 pt or 0.75 in. It also makes a PDF preview with LibreOffice or Chrome and prints the page count. A Chrome preview only approximates Word, so ask the person to open the file in Word and tell you if it runs past one page.

If you cannot run Python, make the document with the tools you have and the same limits. If you have none, give text they can paste into Word.

## Check it with them

1. Compare every line with the fact list. Fix or cut any line without a confirmed fact.
2. Look at the rendered page if you can. Check for one page, readable text and aligned dates.
3. Give them the file, the few facts still missing, and the three lines an interviewer will most likely ask about.
4. Say: "Read every line. Change anything that is not quite what you did. You need to be able to talk through all of it."
5. Suggest they send it to one person who knows the field.

Do not publish the resume, send it to anyone or apply for a job unless they ask.
