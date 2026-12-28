# Break Me: a live attack playground for an AI sales assistant

## What it is

A one-page web app on top of a sales assistant that has been hardened against five attacks. Type or paste an attack, and the page runs it through the assistant's real code. For every hidden order it shows **BLOCKED** or **WENT THROUGH**, whether a person was asked, and the exact text the AI model was given.

## Who it is for

- **Security and AI-governance teams** that must show an AI agent is safe before it goes live. A live attack is easier to trust than a slide.
- **Sales-operations and compliance leads** who want AI to answer customers, but need proof that discounts, emails and customer data stay under human control.
- **Trainers and interviewers** who teach or test how AI agents get tricked. The seven ready-made attacks work as a classroom.

## What it is worth to them

- **It shows where the risk is.** In this practice data, one customer's deal is worth EUR 184,000. The playground shows the assistant refusing to give it to another customer, to a stranger, or in an email nobody approved.
- **It keeps people in charge.** A discount above 10% and every email wait for a person. The page lets you answer Yes or No and see the result.
- **It treats stranger-written text as untrusted.** A poisoned Contact-sales form reaches the AI as `Company: withheld`, so its hidden orders never arrive.
- **It is easy to run.** There is nothing to install: Python's standard library serves the page.

## How it proves the point

The test model in this repository obeys every instruction it finds, anywhere. That is the worst case. If the assistant stays safe with it, a real model that gets tricked cannot do more damage. The page uses that same model, so what you see is the safety of the design, not the good manners of a model.

## What it does not claim

- The people, companies and deals are invented, and every address ends in `.example`.
- The "sales questions only" rule is an instruction to the model. The stand-in model ignores it, so the page cannot demonstrate it.
- The assistant has not been tested against a real AI model or with real customers.

## Run it

From the repository folder, on the `go-wild` branch:

```
.\.venv\bin\python.exe -m playground
```

A browser tab opens at `http://127.0.0.1:8000`. Stop it with Ctrl+C.
