import os


class CommitScriptGenerator:
    """Generate a shell script that commits project files."""

    EXCLUDED_DIRS = {
        "venv",
        ".venv",
        "__pycache__",
        ".git",
    }

    def __init__(self):
        self.source_files = []

    def find_source_files(self):
        """Find Python files and README.md files."""
        for root, dirs, files in os.walk("."):
            dirs[:] = [
                directory
                for directory in dirs
                if directory not in self.EXCLUDED_DIRS
            ]

            for filename in files:
                if (
                    filename.endswith(".py")
                    or filename.lower() == "readme.md"
                ):
                    filepath = os.path.join(root, filename)
                    self.source_files.append(filepath)

    def create_script(self):
        """Create the commit.sh file."""
        with open(
            "commit.sh",
            "w",
            encoding="utf-8",
        ) as file:
            file.write("#!/bin/bash\n\n")

            for filepath in self.source_files:
                filename = os.path.basename(filepath)

                file.write(f'git add "{filepath}"\n')
                file.write(
                    f'git commit -m "added {filename}"\n\n'
                )

            if os.path.isdir("assets"):
                file.write('git add "assets"\n')
                file.write(
                    'git commit -m "added assets"\n\n'
                )

    def run(self):
        """Generate the commit script."""
        self.find_source_files()
        self.create_script()

        print("commit.sh created successfully!")


class Application:
    """Application entry point."""

    def __init__(self):
        self.generator = CommitScriptGenerator()

    def start(self):
        """Start the commit script generator."""
        self.generator.run()


if __name__ == "__main__":
    Application().start()

