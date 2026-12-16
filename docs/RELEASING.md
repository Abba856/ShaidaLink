# ShaidaLink desktop releases

Pushes and pull requests run the test suite on Python 3.10, 3.12, and 3.13.
Pushing a matching version tag builds standalone Linux and Windows x64
executables and publishes them as GitHub Release assets.

## Release a version

1. Update `project.version` in `pyproject.toml` and add release notes to
   `CHANGELOG.md`.
2. Merge the release commit to the default branch.
3. Create and push a matching semantic version tag, for example:

   ```sh
   git tag v1.0.1
   git push origin v1.0.1
   ```

4. Follow the **Desktop Release** workflow in the repository's Actions tab.

The Windows executable does not bundle HID Global's proprietary DigitalPersona
driver or SDK DLLs. Install those on Windows machines that will use a physical
scanner. The mock scanner works without the vendor SDK.
