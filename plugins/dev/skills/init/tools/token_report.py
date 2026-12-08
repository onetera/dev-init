#!/usr/bin/env python3
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import time
from datetime import datetime

cache_read_weight = 0.1
cache_write_5m_weight = 1.25
cache_write_1h_weight = 2.0
output_weight = 5.0
handoff_threshold_tokens = 250000
cache_rewrite_min_tokens = 50000
idle_gap_seconds = 300
top_agent_count = 15


def config_dir():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')


def transcript_dir(project_path):
    project_key = re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(project_path))
    return os.path.join(config_dir(), 'projects', project_key)


def transcript_files(project_path):
    base = transcript_dir(project_path)
    return glob.glob(base + '/*.jsonl') + glob.glob(base + '/*/subagents/*.jsonl')


def parse_time(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def weighted_cost(usage):
    cache_creation = usage.get('cache_creation') or {}
    write_1h = cache_creation.get('ephemeral_1h_input_tokens', 0)
    write_5m = usage.get('cache_creation_input_tokens', 0) - write_1h
    return (usage.get('input_tokens', 0) + cache_write_5m_weight * write_5m
            + cache_write_1h_weight * write_1h
            + cache_read_weight * usage.get('cache_read_input_tokens', 0)
            + output_weight * usage.get('output_tokens', 0))


def context_tokens(usage):
    return (usage.get('input_tokens', 0) + usage.get('cache_read_input_tokens', 0)
            + usage.get('cache_creation_input_tokens', 0))


def agent_name(path):
    meta_path = path[:-len('.jsonl')] + '.meta.json'
    if os.path.exists(meta_path):
        with open(meta_path) as meta_file:
            meta = json.load(meta_file)
        return meta.get('name') or meta.get('agentType') or os.path.basename(path)
    if '/subagents/' in path:
        return os.path.basename(path)[:-len('.jsonl')]
    return 'main:' + os.path.basename(path)[:8]


def assistant_turns(path, since_epoch):
    seen_ids = set()
    with open(path, errors='ignore') as transcript:
        for line in transcript:
            if '"usage"' not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            message = record.get('message')
            if record.get('type') != 'assistant' or not isinstance(message, dict):
                continue
            if 'usage' not in message or message.get('id') in seen_ids:
                continue
            turn_time = parse_time(record['timestamp'])
            if turn_time < since_epoch:
                continue
            seen_ids.add(message.get('id'))
            yield turn_time, message['usage']


def summarize_agent(path, since_epoch):
    summary = collections.Counter()
    contexts = []
    previous_time = None
    for turn_time, usage in assistant_turns(path, since_epoch):
        summary['cost'] += weighted_cost(usage)
        summary['turns'] += 1
        summary['cache_read'] += cache_read_weight * usage.get('cache_read_input_tokens', 0)
        summary['output'] += output_weight * usage.get('output_tokens', 0)
        contexts.append(context_tokens(usage))
        is_rewrite = usage.get('cache_creation_input_tokens', 0) > cache_rewrite_min_tokens
        if previous_time and is_rewrite and turn_time - previous_time > idle_gap_seconds:
            summary['idle_rewrite'] += cache_write_5m_weight * usage['cache_creation_input_tokens']
        previous_time = turn_time
    return summary, contexts


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * fraction))] if ordered else 0


def commit_times(project_path, since_epoch, commit_pattern):
    command = ['git', '-C', project_path, 'log', '--no-merges', f'--since=@{int(since_epoch)}', '--format=%ct %s']
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        return []
    times = []
    for line in result.stdout.splitlines():
        stamp, _, subject = line.partition(' ')
        if re.search(commit_pattern, subject):
            times.append(int(stamp))
    return sorted(times)


def print_throughput(project_path, since_epoch, total, commit_pattern):
    times = commit_times(project_path, since_epoch, commit_pattern)
    if not times:
        print(f'완료 커밋(제목 패턴 {commit_pattern!r}) 0 건 — 커밋당 지표 없음')
        return
    gaps = [later - earlier for earlier, later in zip(times, times[1:])]
    median_gap_hours = percentile(gaps, 0.5) / 3600 if gaps else 0
    print(f'완료 커밋 {len(times)} 건(제목 패턴 {commit_pattern!r}), '
          f'커밋당 가중 비용 {total / len(times) / 1e6:.2f} M, 커밋 간격 중앙 {median_gap_hours:.1f} 시간')


def print_report(project_path, days, commit_pattern):
    since_epoch = time.time() - days * 86400
    agents = []
    for path in transcript_files(project_path):
        if os.path.getmtime(path) < since_epoch:
            continue
        summary, contexts = summarize_agent(path, since_epoch)
        if summary['turns']:
            agents.append((agent_name(path), summary, contexts))
    total = sum(summary['cost'] for _, summary, _ in agents) or 1
    print(f'기간 {days} 일, 에이전트 {len(agents)} 개, 가중 비용 {total / 1e6:.1f} M (입력 1 기준)')
    print_throughput(project_path, since_epoch, total, commit_pattern)
    print_breakdown(agents, total)
    print_top_agents(agents, total)


def print_breakdown(agents, total):
    parts = collections.Counter()
    for _, summary, _ in agents:
        for key in ('cache_read', 'output', 'idle_rewrite'):
            parts[key] += summary[key]
    labels = {'cache_read': '캐시 읽기', 'output': '출력', 'idle_rewrite': '5 분 넘는 공백 뒤 캐시 재작성'}
    for key, label in labels.items():
        print(f'  {label}: {100 * parts[key] / total:.1f} %')
    all_contexts = [value for _, _, contexts in agents for value in contexts]
    over_threshold = sum(1 for value in all_contexts if value > handoff_threshold_tokens)
    print(f'  턴 컨텍스트 중앙 {percentile(all_contexts, 0.5) // 1000} K, '
          f'p90 {percentile(all_contexts, 0.9) // 1000} K, '
          f'{handoff_threshold_tokens // 1000} K 초과 턴 {100 * over_threshold / max(1, len(all_contexts)):.0f} %')


def print_top_agents(agents, total):
    print('비용 상위 에이전트')
    ranked = sorted(agents, key=lambda item: -item[1]['cost'])[:top_agent_count]
    for name, summary, contexts in ranked:
        print(f'  {name[:32]:32} {100 * summary["cost"] / total:5.1f} %  '
              f'턴 {summary["turns"]:5}  최대 컨텍스트 {max(contexts) // 1000} K')


def last_context(path):
    last_tokens = 0
    for _, usage in assistant_turns(path, 0):
        last_tokens = context_tokens(usage)
    return last_tokens


def print_live(project_path, minutes):
    cutoff = time.time() - minutes * 60
    paths = glob.glob(transcript_dir(project_path) + '/*/subagents/*.jsonl')
    for path in sorted(paths, key=os.path.getmtime):
        if os.path.getmtime(path) < cutoff:
            continue
        tokens = last_context(path)
        verdict = '교체' if tokens >= handoff_threshold_tokens else '유지'
        print(f'{agent_name(path)}\t{tokens // 1000}K\t{verdict}')


def main():
    parser = argparse.ArgumentParser(description='Claude Code 세션 전사로 토큰 사용을 잰다')
    parser.add_argument('mode', choices=['report', 'live'])
    parser.add_argument('--project', default=os.getcwd())
    parser.add_argument('--days', type=float, default=7)
    parser.add_argument('--minutes', type=float, default=60)
    parser.add_argument('--commit-pattern', default='.', help='완료 단위로 셀 커밋 제목 정규식(예: ^M[0-9]+)')
    arguments = parser.parse_args()
    if arguments.mode == 'report':
        print_report(arguments.project, arguments.days, arguments.commit_pattern)
    else:
        print_live(arguments.project, arguments.minutes)


if __name__ == '__main__':
    main()
