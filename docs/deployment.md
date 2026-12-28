# Deployment handoff

The current release is local only. No repository, account, hosting resource or public link was created. Use the native README instructions for the demo.

## Optional isolated local deployment

Install Docker with Compose v2 and complete the native data import first. Stop the native app with Ctrl+C before starting another copy. Run the following from the repository root.

```sh
docker compose config
docker compose up --build -d
docker compose ps
docker compose logs --tail 30
```

Open [the website](http://127.0.0.1:3000) and [health check](http://127.0.0.1:3000/api/health). The API is internal. Only port 3000 on loopback is published. Stop with `docker compose down`. This machine lacks Docker, so this path still needs a container smoke test.

The build excludes raw data, the name map, all databases and local credentials. Only the imported SQLite file and the amendment row index are mounted read-only at runtime. Missing files must stop startup. Keep the import and verification outside the serving containers. Recreate the containers after replacing the snapshot. The two images share a Dockerfile. For a different backend set the web image's API_ORIGIN build argument to the trusted backend origin without a trailing slash.

## Before any future public release

1. Obtain approval for the host, repository visibility and costs. Review Git history, including author metadata, and the licence obligations in the README. Check the public fields and redaction limitations. Never upload raw files or the private mapping.
2. Test the Compose stack locally. For a hosted installation, run the two services on a private network with a persistent read-only volume. Expose only the web service through HTTPS. Configure timeouts, resource limits and rate limiting. Monitor memory with one API worker first because it caches the snapshot. Use a private volume for reviewed build files.
3. Confirm /api/health reports 46,608 tenders for this version. Review the demo script from start to finish, including downloads and mobile layout. Test a cold startup. Keep the local snapshot available offline.
4. In a signed-out browser, clone the eventual GitHub link, play the entire 3–5 minute video and load the optional live demo. Only submit links verified this way. No live link exists today.
