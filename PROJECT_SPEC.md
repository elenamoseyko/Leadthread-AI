# LeadThread AI original project brief

> This is the original course scope. See the [current implementation](ARCHITECTURE.md) and [interactive demo](https://elenamoseyko.github.io/Leadthread-AI/) for the working prototype.

## Goal

Build a multi-agent system that analyzes synthetic email threads, Zoom meeting notes, and mock LinkedIn-style professional profiles to create CRM records, identify action items, and recommend the next sales action.

## Core Demo Scenario

A lead asks for pricing and security documentation during a Zoom meeting. Pricing is sent by email, but the security document is forgotten. The agent detects the missed commitment, updates the CRM, and drafts a follow-up for human approval.

## Data Sources

* Synthetic email inbox
* Synthetic Zoom meeting notes
* Mock LinkedIn-style professional profiles
* CRM

## Agents

1. Lead Discovery Agent
2. Identity Resolution Agent
3. Meeting Intelligence Agent
4. CRM and Action Item Agent
5. Strategy Agent

## Required Features

* Identify leads from emails
* Match identities across email, Zoom, and LinkedIn profiles
* Extract needs, objections, commitments, and action items
* Create a chronological relationship timeline
* Create or update a CRM draft
* Recommend the next best sales action
* Draft a personalized follow-up message
* Require human approval before external communication

## Course Concepts

* ADK 2.0 multi-agent workflow
* MCP server
* Agent Skills
* Security controls
* Evaluation
* Antigravity development workflow

## Security Rules

* Use synthetic data only
* Do not connect to real Gmail, Zoom, or LinkedIn
* Do not send emails automatically
* Do not merge uncertain identities automatically
* Every major conclusion must include source evidence
* Human approval is required before CRM writes and follow-up actions
* API keys and secrets must never be committed to GitHub

## Out of Scope

* Live Gmail integration
* Live Zoom integration
* LinkedIn scraping
* Automatic email sending
* Full commercial CRM
* Complex authentication
* Production deployment during the first build phase
