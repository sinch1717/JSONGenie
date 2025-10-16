# JSONGenie Frontend

React-based frontend for JSONGenie - AI-Powered JSON Transformation Engine.

## Features

- 🎨 **Modern UI**: Built with React, Tailwind CSS, and ShadCN UI
- 📝 **Monaco Editor**: Syntax-highlighted JSON editing
- ⚡ **Real-time Preview**: Live transformation preview
- 🔍 **Validation**: Built-in JOLT spec validation
- 📊 **Analysis**: Detailed rule-by-rule explanations
- 💾 **Import/Export**: Upload JSON files and download specs
- 📱 **Responsive**: Works on desktop and mobile

## Prerequisites

- Node.js 18+ and npm/yarn
- Backend server running at http://localhost:8000

## Quick Start

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` if needed:
```bash
VITE_API_BASE_URL=http://localhost:8000
```

### 3. Start Development Server
```bash
npm run dev
```

The app will be available at http://localhost:5173

## Usage

### Basic Workflow

1. **Enter Source JSON**: Type or paste your JSON data in the "Source JSON" panel
2. **Write Instruction**: Describe your transformation in natural language
3. **Generate**: Click "Generate JOLT Spec" to create the transformation
4. **Preview**: Click "Preview Transformation" to see the results
5. **Export**: Download the JOLT spec or transformed output

### Using Templates

Click "Load Template" to use pre-built sample JSON structures:
- Simple Object
- Nested Structure
- With Arrays
- Complex API Response

### Sample Instructions

Try these example instructions:
- "Rename name to userName and email to userEmail"
- "Move user.profile fields to top level"
- "Remove all password and ssn fields"
- "Add default status of 'active' to all records"
- "Convert firstName and lastName to fullName"

## Project Structure
```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/              # Reusable UI components
│   │   │   ├── Button.jsx
│   │   │   ├── Card.jsx
│   │   │   ├── Input.jsx
│   │   │   └── ...
│   │   ├── JsonEditor.jsx   # Monaco editor wrapper
│   │   ├── JoltViewer.jsx   # JOLT spec viewer
│   │   ├── ResultPanel.jsx  # Results display
│   │   └── InstructionInput.jsx
│   ├── pages/
│   │   └── EditorPage.jsx   # Main editor page
│   ├── services/
│   │   └── api.js           # API client
│   ├── lib/
│   │   └── utils.js         # Utility functions
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── public/
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
└── README.md
```

## Available Scripts

### Development
```bash
npm run dev          # Start dev server
npm run build        # Build for production
npm run preview      # Preview production build
npm run lint         # Run ESLint
```

### Testing
```bash
npm run test         # Run tests
npm run test:ui      # Run tests with UI
```

## API Integration

The frontend communicates with the backend via REST API:

### Endpoints Used

- `POST /api/generate` - Generate JOLT spec from instruction
- `POST /api/validate` - Validate JOLT specification
- `POST /api/analyze` - Get detailed rule analysis
- `POST /api/preview` - Preview transformation output
- `GET /health` - Check backend health

### API Client

The `api.js` service provides typed functions for all endpoints:
```javascript
import { generateJolt, validateJolt, analyzeJolt, previewTransformation } from '@/services/api'

// Generate JOLT spec
const result = await generateJolt(sourceJson, instruction, { run_preview: true })

// Validate spec
const validation = await validateJolt(joltSpec, sampleJson)

// Analyze spec
const analysis = await analyzeJolt(joltSpec, sourceJson)

// Preview transformation
const preview = await previewTransformation(sourceJson, joltSpec)
```

## Customization

### Changing API URL

Update `.env`:
```bash
VITE_API_BASE_URL=https://your-api-domain.com
```

### Theming

Colors and styling are configured in `tailwind.config.js` and `src/index.css`.

To customize colors, edit the CSS variables in `src/index.css`:
```css
:root {
  --primary: 221.2 83.2% 53.3%;
  --secondary: 210 40% 96.1%;
  /* ... */
}
```

### Adding Components

Create new components in `src/components/`:
```jsx
// src/components/MyComponent.jsx
import React from 'react'
import { Card } from '@/components/ui/Card'

const MyComponent = ({ data }) => {
  return (
    <Card>
      {/* Your component */}
    </Card>
  )
}

export default MyComponent
```

## Monaco Editor Configuration

The JSON editor uses Monaco Editor with custom configuration:
```javascript
{
  readOnly: false,
  minimap: { enabled: false },
  fontSize: 14,
  lineNumbers: 'on',
  scrollBeyondLastLine: false,
  automaticLayout: true,
  tabSize: 2,
  wordWrap: 'on',
  formatOnPaste: true,
  formatOnType: true,
}
```

## Troubleshooting

### Backend Connection Issues

If you see "Backend is offline":

1. Ensure backend is running: `cd backend && uvicorn app.main:app --reload`
2. Check backend is accessible at http://localhost:8000
3. Verify CORS settings allow localhost:5173

### Build Errors
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Vite cache
rm -rf .vite
```

### Monaco Editor Not Loading

Ensure `@monaco-editor/react` is installed:
```bash
npm install @monaco-editor/react
```

## Deployment

### Build for Production
```bash
npm run build
```

Output will be in `dist/` directory.

### Deploy to Vercel
```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

### Deploy to Netlify
```bash
# Build
npm run build

# Deploy dist/ folder to Netlify
```

### Environment Variables

For production, set these environment variables:
```bash
VITE_API_BASE_URL=https://your-production-api.com
```

## Performance Optimization

### Code Splitting

Vite automatically splits code by routes and components.

### Lazy Loading

Load heavy components lazily:
```jsx
const HeavyComponent = React.lazy(() => import('./HeavyComponent'))

function App() {
  return (
    <React.Suspense fallback={<div>Loading...</div>}>
      <HeavyComponent />
    </React.Suspense>
  )
}
```

### Monaco Editor Optimization

Monaco is loaded asynchronously and only when needed.

## Browser Support

- Chrome/Edge: Latest 2 versions
- Firefox: Latest 2 versions
- Safari: Latest 2 versions

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write/update tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

- GitHub Issues: https://github.com/jsongenie/jsongenie/issues
- Documentation: https://github.com/jsongenie/jsongenie/wiki
- API Docs: http://localhost:8000/docs