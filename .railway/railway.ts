// Railway Infrastructure as Code for the demo neobank. DEMO ONLY: fake customers, fake money.
//
// One Postgres database and two services built from the repo's Dockerfile (its last
// stage, `runtime`). Preview with `railway config plan`, apply with `railway config apply`
// (or the "Railway config" GitHub workflow, once enabled). Option names follow the
// `railway` npm package 3.20.x types (DeployConfig / BuildConfig).
import { defineRailway, github, postgres, preserve, project, service, type BuildConfig } from "railway/iac";

const REPO = "vijaygwu/shortfall";
// Railway deploys from `demo-live`, not `main`: merges to main never redeploy the demo.
// The branch moves forward only when the founder OKs a deploy (docs/plans/demo-deploy.md).
const source = github(REPO, { branch: "demo-live" });

// Rebuild only when something that goes into the image changes.
const build: BuildConfig = {
  builder: "DOCKERFILE",
  dockerfilePath: "Dockerfile",
  watchPatterns: [
    "Dockerfile",
    "ml/pyproject.toml",
    "ml/src/**",
    "services/demo/pyproject.toml",
    "services/demo/src/**",
    "requirements/runtime.lock",   // the image installs from it (FR-A3)
  ],
};

export default defineRailway(() => {
  const db = postgres("postgres");

  // DEMO_PASSWORD and SESSION_SECRET are never written here. Set them once in Railway
  // (see README, "Deploy"); preserve() keeps whatever value Railway already holds.
  // The app refuses to start on Railway if either is missing or still a dev default.
  const env = {
    DATABASE_URL: db.env.DATABASE_URL,
    DEMO_PASSWORD: preserve(),
    SESSION_SECRET: preserve(),
    SESSION_HTTPS_ONLY: "1",
    DEMO_CUSTOMERS: "40",
  };

  const web = service("web", {
    source,
    build,
    deploy: {
      startCommand: "shortfall-demo web",
      preDeployCommand: ["shortfall-demo seed --if-empty"],
      healthcheckPath: "/healthz",
      healthcheckTimeout: 120,
      restartPolicyType: "ON_FAILURE",
      restartPolicyMaxRetries: 5,
    },
    env,
  });

  // Moves the demo date forward one day and refreshes forecasts. 06:00 UTC daily.
  const dailyCron = service("daily-cron", {
    source,
    build,
    deploy: {
      startCommand: "shortfall-demo daily",
      cronSchedule: "0 6 * * *",
      restartPolicyType: "NEVER",
    },
    env,
  });

  return project("shortfall-demo", { resources: [db, web, dailyCron] });
});
