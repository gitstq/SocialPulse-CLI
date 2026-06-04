# Contributing to SocialPulse-CLI

Thank you for your interest in contributing to SocialPulse-CLI! 🎉

## 📋 How to Contribute

### Reporting Bugs
1. Check if the issue has already been reported in [Issues](https://github.com/gitstq/SocialPulse-CLI/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Your environment (OS, Python version)
   - Relevant logs or screenshots

### Submitting Pull Requests
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature-name`)
3. Make your changes with clear commit messages
4. Write/update tests for your changes
5. Ensure all tests pass (`python -m pytest tests/`)
6. Submit a PR with a clear description

### Commit Message Convention
We follow the Angular commit convention:
- `feat: add new feature`
- `fix: fix a bug`
- `docs: update documentation`
- `refactor: code refactoring`
- `test: add/update tests`
- `chore: maintenance tasks`

### Code Style
- Follow PEP 8 guidelines
- Use type hints where appropriate
- Add docstrings to all public functions and classes
- Keep functions focused and small

### Adding New Data Sources
1. Create a new fetcher class in `socialpulse/fetcher.py`
2. Implement the `fetch()` method returning normalized items
3. Add the source to the source registry in `__init__.py`
4. Update configuration defaults in `config.py`
5. Add tests for the new fetcher

## 📄 License
By contributing, you agree that your contributions will be licensed under the MIT License.
