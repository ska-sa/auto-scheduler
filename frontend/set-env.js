const fs = require('fs');
const path = require('path');

const API_BASE_URL = process.env.API_BASE_URL || 'https://localhost/api/v1';
const OPT_API = process.env.OPT_API
const OPT_API_SECRET = process.env.OPT_API_SECRET

const content = `export const environment = {
    production: true,
    apiBaseURL: "${API_BASE_URL}",
    optURL: "${OPT_API}",
    optObsApiKey: "${OPT_API_SECRET}",
};
`;

fs.writeFileSync(
  path.join(__dirname, 'src/environments/environment.ts'),
  content
);
