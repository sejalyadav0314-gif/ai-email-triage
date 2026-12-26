# ai-email-triage

AI-powered email triage bot in Python. Reads emails, classifies them into Urgent, Placement, Reply Later, or Ignore using the Gemini API, drafts replies, and writes a Markdown report.# AI Email Triage Bot



A Python tool that reads your emails, uses the Gemini API to sort each one into a category, drafts replies where needed, and writes a Markdown report.



\## Categories



\- \*\*Urgent:\*\* deadlines or time-sensitive requests within 24 hours

\- \*\*Placement/Opportunity:\*\* job, internship, or recruiting messages

\- \*\*Reply Later:\*\* a real person needs an answer, but it isn't time-sensitive

\- \*\*Ignore:\*\* newsletters, promotions, spam, or automated notices



\## Features



\- Classifies each email with an AI model and returns structured JSON

\- Drafts short replies for emails that need one

\- Prints a terminal alert and an optional Windows pop-up for urgent emails

\- Writes a categorized report to `output/report.md`

\- Retries failed API calls and handles network errors without crashing



\## Setup



1\. Clone the repository and open the folder.

2\. Create and activate a virtual environment:

&#x20;  ```

&#x20;  python -m venv venv

&#x20;  .\\venv\\Scripts\\Activate.ps1

&#x20;  ```

3\. Install the libraries:

&#x20;  ```

&#x20;  pip install -r requirements.txt

&#x20;  ```

4\. Get a free API key from \[Google AI Studio](https://aistudio.google.com/apikey).

5\. Create a file named `.env` in the project folder and add:

&#x20;  ```

&#x20;  GEMINI\_API\_KEY=your\_key\_here

&#x20;  ```



\## Usage



1\. Put `.txt` emails in the `emails/` folder. Use fictional emails only.

2\. Run the script:

&#x20;  ```

&#x20;  python main.py

&#x20;  ```

3\. Open `output/report.md` to see the results.



\## Example



\*\*Input\*\* (`emails/urgent\_deadline.txt`):



```

Subject: Project submission due tomorrow



Hi Students,



The mini project report must be submitted through the portal by 5 PM tomorrow.

```



\*\*Output\*\* (in `output/report.md`):



```

\## Urgent



\- \*\*urgent\_deadline.txt\*\*

&#x20; - Reason: The email specifies a strict deadline of tomorrow for a project submission.

&#x20; - Needs reply: False

```



\## What I learned



\[The biggest challenge was the Gemini API. I ran into repeated 503 (server overloaded) and 429 (quota limit) errors, so I learned to read each error, add retries with growing waits, handle network failures without crashing, and switch models when one was unavailable. The project taught me to write functions that fail safely, parse AI responses that aren't always clean, and manage a project with Git and GitHub.]



\## Future improvements



\- Connect to Gmail so the tool reads live inbox messages

\- Improve the prompt so drafts never invent details

\- Turn the tool into a Streamlit web app

