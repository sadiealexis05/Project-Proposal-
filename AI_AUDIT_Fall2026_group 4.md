# **AI\_AUDIT— Team AI Verification Log**

CS 4379H Cryptography, Fall 2026

**Team name/number:** Group Project 4 – Teagan Hawkins, Sadie Salcido, Jackie Medrano

**Paper**: Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-sliced Implementations

**AI assistant(s) used (name and version, e.g., “ChatGPT (GPT-5), Claude (Sonnet 5)”):** claude, gemini, chat-gpt

## **How to use this log**

AI use in this project is required, not banned. Every AI output your team relies on (a claim you repeat, a citation you include, code you commit, an idea you adopt) must appear here as one row, whether or not it turned out to be correct. You do not need to log throwaway drafts or outputs you discarded without using.

One log per team, kept in the root of your GitHub repository and updated as you work, not reconstructed at the end. Commit history should show it growing over the semester. The completeness and honesty of this log is graded under Project Code; catching an AI error earns credit, hiding one costs it.

## **Categories**

| Code | Category |
| :---- | :---- |
| FC | Fabricated citation (paper, author, or venue that does not exist or does not say what was claimed) |
| NA | Nonexistent API or function (library, method, flag, or parameter that does not exist) |
| MR | Misstated result (real source, but the number, finding, or claim is wrong) |
| CW | Code runs but is wrong (executes without error, output is incorrect) |
| OC | Overclaim (true in a narrow case, stated as general) |
| OK | Verified correct (the output survived verification) |

## **Log**

*Role is one of: Reviewer, Archaeologist, Student Researcher, Reproducibility Checker, Quanta Correspondent. Add rows as needed.*

| \# | Date | Role | What the AI claimed or produced (short quote or summary) | Category | Verified? (yes / no / partially) | How you checked it (source, test, experiment) | Team member |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | 10/3 | Student Researcher | AI suggested using Hardware Acceleration of Higher-Order Masked Comparison as a potential project Idea claiming it as a viable follow up to the research paper. | OC | Partially | After looking into it, Hardware Acceleration involves heavy computing machines, making the idea too technically advanced to be feasible. | Teagan |
| 2 | 10/3 | Student Researcher | AI suggested Automated Leakage Assessment of Bit-Spliced Masked Comparisons as a potential project. | OS | Yes | This idea would have required side channel analysis machines, which we don’t have. | Teagan |
| 5 | 11/19 | Student researcher | AI/LLM provided examples and explanations regarding guidance on polynomial arithmetic, error-vector calculations | OK | yes | Checked the calculations and ran a sample code segment using unit testing | jackie |
| 7 | 11/20  | Student researcher | AI/LLM helped explain higher-order masking and how it can be recreated using our research paper | OK | partially | Well i was asking it to explain the subject to me, so the only reliable source was our research paper. | jackie |
| 6 | 11/24 | Reproducibility checker | AI/LLm provided debugging suggestions and helped out when troubleshoot error messages in code segments | OK | yes | Kept running pytest to see if it would pass after altering bugs | jackie |
| 3 | 11/27 |  | Asked Claude.ai to create testing suggestions for the error vector variables. | OK | Partially | I checked it by looking into the potential failure rates given the error distribution. | Teagan |
| 4 | 11/29 |  | Asked [Claude.ai](http://Claude.ai) to create a testing algorithm and provide comments on how it ran. | OK | Yes | Ran tests to compare it’s results using the code it generated. | Teagan |
| 8 |  | Student Researcher  | ChatGPT helped me understand the research paper by breaking down the different masking techniques and explaining how higher-order masking works.  | OK | Partially  | Compared the explanations with the concepts in our research paper.  | Sadie  |
| 9 |  | Student Researcher  | ChatGPT helped me understand different sections of `masking.py`, including arithmetic masking, Boolean masking, A2B conversion, and masked comparison.  | OK  | Partially  | Reviewed the code and ran unit tests to check that the functions produced the expected results.  | Sadie  |
| 10 |  |  |  |  |  |  |  |

## **End-of-semester summary (fill in before the final demo)**

* Total AI outputs logged: \_\_8\_\_\_\_    Verified correct: \_\_4\_\_\_\_    Failed(Paritally) verification: \_\_4\_\_\_\_

* The two most consequential AI failures (present these in Task 6, lessons learned):

  Failure 1: sometimes the ai would hallucinate in the sense that it would restate the same sentences or ask the same questions again

  Failure 2: depending on the LLM it would give more or less info regarding the chat subject

* Which verification habit saved your team the most time?

  0. For me, what helped me the most was running the unit test consistently to see if any code segments I implemented were actually creating correct outputs against the automatic expected mathematical results. \- jackie