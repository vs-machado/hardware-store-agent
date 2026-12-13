# Repository instructions

- Write all Git commit messages in English.
- Keep Git history linear. Always use rebase to incorporate upstream changes and integrate branches by fast-forward only. Never create merge commits.
- Write repository documentation in English, including README files and `DESIGN.md`. Quote UI labels in their original language when referring to them in documentation.
- Use Brazilian Portuguese (`pt-BR`) for user-facing UI text and locale-sensitive formatting.
- Keep imports at the top of each module. Document any necessary exception at the import site.
- Follow PEP 257 for Python docstrings. Document public modules, classes, functions, and properties in English, focusing on contracts and behavior that type hints do not convey.
- As exception handling grows, split `backend/exception_handlers.py` into modules by responsibility (such as inventory, authentication, and database). Keep `register_exception_handlers(app)` as the single registration entry point in `backend/main.py`.
- Enable the pre-commit hook using `README.md`. Resolve all lint and format warnings and errors before committing.
