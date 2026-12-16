---
name: policy-summary
description: Summarize a company policy document into its key rules, numbers and conditions, with a citation for every point. Use when the user asks for a summary or overview of a policy.
---
# Policy summary

1. Read the output template with read_skill_file(name="policy-summary", path="template.md").
2. Call search_documents two or three times with different queries that cover the policy's main topics (entitlements, conditions, exceptions).
3. Group what you find under one short heading per topic.
4. For each rule, give the exact number or limit and its condition, followed by its citation, like [file.pdf p.2].
5. Never fill a gap from general knowledge. If a topic has no passage, say so.
6. Follow the template's "Not covered" line for anything the user asked about that the documents don't mention.