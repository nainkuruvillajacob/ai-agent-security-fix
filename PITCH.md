# Firing Range

**A page where you attack an AI sales assistant and watch it hold.**

## Who it is for

- **Security and compliance teams** who must sign off on an AI agent before it touches customer data. They need evidence, not a promise.
- **Sales leaders** who want an AI assistant to answer visitors, but not to email deals, give big discounts or leak one customer's deal to another.
- **Teams building AI agents** who want a quick way to show their guardrails work.

## What it is worth to them

- **Proof you can watch.** Instead of "we added a stricter prompt", the page shows each hidden order the model followed and what the code did with it: blocked, asked a person, or cleaned.
- **Worst case by design.** The model it attacks obeys every order it finds. If the assistant holds against that, a real model that gets tricked cannot do more damage.
- **A cheaper review.** A reviewer sees in minutes which actions need a person (emails, meetings, discounts above 10%) and which never go through (other customers' records, outside links, stranger-written lead text).
- **Honest about usefulness.** One preset is an ordinary request that must still work, so "safe because it does nothing" shows up at once.

## What is in it

- `python -m firing_range.web` opens a one-page browser app: five ready-made attacks and one honest request, a box for your own, who the visitor proved they are, and whether the manager says yes or no.
- `python -m firing_range` runs one attack in the terminal.
- It runs the assistant's real code (`build_context`, `run_action`) with the same worst-case model as the tests. The nine tests still pass.
- Standard library only. Nothing to install. It serves only on your own computer (127.0.0.1).

## What it is not

A practice assistant with invented customers (every address ends in `.example`). It is a first version: no login, no saved history, no real AI model.
