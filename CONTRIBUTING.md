# Contributing to android-deploy-kit

Thanks for considering a contribution! This project thrives because of people like you.

## Getting Started

1. **Fork & clone** the repository:
   ```bash
   git clone https://github.com/<your-username>/android-deploy-kit.git
   cd android-deploy-kit
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install in editable mode** with dev dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

4. **Run the tests**:
   ```bash
   pytest
   ```

## Development Guidelines

### Code Style

- Target **Python 3.9+** — avoid newer syntax that breaks compatibility.
- Use **type hints** on all public functions.
- Keep the project **zero-dependency** (stdlib only) for runtime. Dev tools (pytest, ruff) are fine in `[project.optional-dependencies]`.
- Prefer clarity over cleverness.

### Commit Messages

Use clear, descriptive commit messages:
```
fix: handle missing local.properties gracefully
feat: add --no-launch flag to skip app launch after install
docs: improve wireless ADB setup instructions
```

### Testing

- Add or update tests in the `tests/` directory for any new functionality.
- Run the full test suite before submitting a PR:
  ```bash
  pytest -v
  ```

### Linting

```bash
ruff check src/
```

## Submitting Changes

1. Create a feature branch from `main`:
   ```bash
   git checkout -b feat/my-feature
   ```

2. Make your changes with clear, focused commits.

3. Ensure tests pass and add tests for new functionality.

4. Push and open a Pull Request against `main`.

5. Describe **what** you changed and **why** in the PR description.

## Reporting Issues

- Use [GitHub Issues](https://github.com/gauravghongde/android-deploy-kit/issues).
- Include your OS, Python version, and the full error output.
- If it's a Gradle/ADB issue, include the relevant config JSON (redact passwords).

## Code of Conduct

Be respectful, constructive, and welcoming. We're all here to make Android development more accessible.

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
