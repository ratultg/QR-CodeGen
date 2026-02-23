# GitHub Actions Signing (Web Launcher)

This workflow builds and signs the web launcher exe on GitHub-hosted Windows runners.

## Required secrets
Create these GitHub Actions secrets in your repo:

- CODESIGN_PFX_BASE64
  - Base64 of your .pfx file.
- CODESIGN_PFX_PASSWORD
  - The .pfx password.
- TIMESTAMP_URL (optional)
  - Defaults to http://timestamp.digicert.com

## How to get the Base64 for your PFX
On a machine where you have the .pfx file:

PowerShell:
```
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\path\to\cert.pfx")) | Set-Clipboard
```

Paste the clipboard contents into the CODESIGN_PFX_BASE64 secret.

## Running the workflow
- Go to Actions in GitHub.
- Run "Build and Sign Web Launcher".
- Download the artifact named QR_CodeGen_Web_signed.

## Notes
- This builds a onefile executable.
