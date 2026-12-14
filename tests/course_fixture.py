"""Synthetic adapter copied only into a temporary Git repository by test_course_cli."""
import sys
from pathlib import Path

SOURCE = 'course/content.md'
ASSETS = ['tools/template', 'tools/lock', 'tools/lds.zip', 'tools/builder']
PROTECTED = ['index.html', 'manifest.json', 'lessons', 'archive', '.github', 'personal']
REVIEWERS = {'teaching', 'technical', 'visual', 'functional', 'delivery'}


def select(repo, lesson, authorization):
    return dict(lessonId=lesson, source=SOURCE, baseline=authorization['baseline'],
                eligible=lesson in authorization['lessons'], prerequisites=[], reason='fixture')


def candidate_files(repo, lesson):
    return [SOURCE]


def build_inputs(repo, lesson):
    return [*ASSETS, 'scripts/course_domain.py']


def required_checks(role, lesson, target='preview'):
    if role == 'build':
        return [f'C0{i}' for i in range(1, 7)]
    if role in ('functional', 'visual'):
        return ['C07', 'C08']
    return [role + '-input', role + '-output']


def protected_paths(repo):
    return PROTECTED


def build_commands(repo, lesson, out):
    return [[sys.executable, 'scripts/course_domain.py', str(out / html)]
            for html in ('preview.html', 'repeat.html')]


if __name__ == '__main__':
    output = Path(sys.argv[1])
    mode = Path('tools/builder').read_text().strip()
    if mode == 'fail' and output.name == 'repeat.html':
        sys.exit('second build failed')
    payload = Path(SOURCE).read_text() + Path('tools/template').read_text()
    if mode == 'drift' and output.name == 'repeat.html':
        payload += 'drift'
    output.write_text('<!doctype html><html><title>fixture</title><p>' + payload + '</p></html>')
