# Security Policy

## Supported versions

This project is currently under active development. Only the latest commit on the default branch is considered supported.

## Reporting a vulnerability

Please do not publish exploitable security issues in a public issue. Contact the repository owner privately through the email address associated with the GitHub repository and include:

- a short description of the issue;
- affected files or endpoints;
- reproduction steps or a proof of concept;
- potential impact; and
- any suggested mitigation.

You should receive an acknowledgement within seven days. Please allow time for investigation and a fix before public disclosure.

## Important security scope

This application fetches user-provided URLs. Before public deployment, it must include SSRF protections that block localhost, private networks, cloud metadata endpoints, unsafe redirects, and unbounded response sizes. This work is explicitly tracked in milestone M8.
