function wait-pr --description 'Wait for a PR to finish CI or be merged'
    argparse auto-merge no-cleanup -- $argv
    if test $status -ne 0; or test (count $argv) -gt 1
        echo 'usage: wait-pr [PR_NUMBER] [--auto-merge] [--no-cleanup]' >&2
        return 2
    end

    set -l pr $argv[1]
    set -l auto_merge (set -q _flag_auto_merge; and echo true; or echo false)
    set -l merge_requested false
    set -l ci_done_seen false

    set -l pr_info (gh pr view $pr --json number,url,title \
        --jq '.number, .url, (.title | gsub("[[:cntrl:]]"; " "))')
    if test (count $pr_info) -ne 3
        if test -n "$pr"
            echo "wait-pr: could not find PR #$pr" >&2
        else
            echo 'wait-pr: could not find a PR for the current branch' >&2
        end
        return 2
    end
    set pr $pr_info[1]
    set -l url $pr_info[2]
    set -l url_parts (string split / -- "$url")
    set -l repo_api "repos/$url_parts[4]/$url_parts[5]"
    set -l title $pr_info[3]
    set -l failed_check '.bucket == "fail" or .bucket == "cancel"'
    set -l failure_line '"\(.name) (\(if .bucket == "fail" then "failed" else "cancelled" end))" | gsub("[[:cntrl:]]"; " ")'
    # A new run's jobs can appear before it replaces a previous run's required check.
    # shortcut: Job URLs distinguish run IDs once jobs report, query Actions if exact attempts or pre-job states are needed.
    set -l check_runs '
        def run_id:
            [select((.workflow // "") != "" and (.event // "") != "")
                | (.link // "") | capture("/actions/runs/(?<id>[0-9]+)(/|$)").id | tonumber][0];
        def run_key: [.workflow, .event] | @json;
        def current($runs):
            map(select(run_id as $id | $id == null or $id == $runs[run_key]));
    '
    set -l failure_filter false
    if string match -qi 'https://github.com/GitoxideLabs/gitoxide/pull/*' -- "$url"
        # Tests pass only runs after all matrix jobs it depends on have finished.
        # shortcut: Optional job names are listed here, update them when the QA matrix changes.
        set failure_filter "($failed_check) and "'.workflow == "ci" and .event == "pull_request"
            and (.name | test("^(Consumer / |(advisories|size|wasm)@)") | not)'
    end

    echo "Watching $url every 12 seconds."
    echo 'Will stop and notify when the PR is merged or CI finishes.'
    if test "$auto_merge" = true
        echo 'Successful CI will trigger a merge.'
    else
        echo 'Completed CI without a merge will be reported as a warning.'
    end
    if set -q _flag_no_cleanup
        echo 'If merged, will run: git fetch'
    else
        echo 'If merged, will run: wt remove -D; and git pull --ff-only'
    end

    printf '\e]2;wait-pr %s#%s\e\\' $url_parts[5] "$pr"
    printf '\e]9;4;3\e\\'
    while true
        set -l pr_state (gh pr view "$url" --json state,baseRefName,mergeable --jq '.state, .baseRefName, .mergeable')

        if test "$pr_state[1]" = MERGED
            printf '\e]9;✅ PR #%s merged: %s\e\\' "$pr" "$title"
            echo ' ✅ merged'
            if set -q _flag_no_cleanup
                git fetch
            else
                wt remove -D; and git pull --ff-only
            end
            set -l cleanup_status $status
            printf '\e]9;4;0\e\\'
            return $cleanup_status
        end

        # gh pr checks --required only lists jobs that have already reported.
        set -l rules_known false
        set -l required_contexts
        if set -q pr_state[2]
            set -l branch (string replace -a / '%2F' -- (string escape --style=url -- "$pr_state[2]"))
            if set required_contexts (gh api "$repo_api/branches/$branch" --hostname "$url_parts[3]" --cache 1m \
                    --jq '.protection.required_status_checks | (.contexts[]?, .checks[]?.context) | @json')
                and set -a required_contexts (gh api "$repo_api/rules/branches/$branch" --hostname "$url_parts[3]" --cache 1m --paginate \
                    --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context | @json')
                set rules_known true
            end
        end
        set -l expected (string join , -- $required_contexts)

        set -l required (gh pr checks "$url" --required --json bucket,event,link,name,workflow \
            --jq '@json' 2>/dev/null)
        if test -z "$required"
            set required '[]'
        end

        set -l ci_status (gh pr checks "$url" --json bucket,event,link,name,workflow \
            --jq "$check_runs
                . as \$reported
                | $required as \$required
                | (\$reported + \$required
                    | group_by(run_key)
                    | map({key: (.[0] | run_key), value: (map(run_id) | max)})
                    | from_entries) as \$runs
                | (\$required | current(\$runs)) as \$required
                | current(\$runs)
                | (\$required | map(select($failed_check))) as \$failed
                | if \$failed != [] then \"failed\", (\$failed[] | $failure_line)
                elif $rules_known and ([$expected] | length > 0)
                    and (\$required | all(.[]; .bucket == \"pass\" or .bucket == \"skipping\"))
                    and all([$expected][]; . as \$name | any(\$required[]; .name == \$name)) then \"done\"
                else map(select($failure_filter)) as \$failed
                    | if \$failed != [] then \"failed\", (\$failed[] | $failure_line)
                    elif $rules_known and ([$expected] | length == 0)
                        and length > 0 and all(.[]; .bucket != \"pending\") then \"done\"
                    elif ($rules_known and ([$expected] | length > 0))
                        or any(.[]; .bucket == \"pending\") or any(\$required[]; .bucket == \"pending\") then \"pending\"
                    else empty end
                end")

        # OSC 1337 clears the variable when the assignment is omitted.
        set -l ci_assignment ''
        switch "$ci_status[1]"
            case pending
                set ci_assignment =cGVuZGluZw==
            case failed
                set ci_assignment =ZmFpbHVyZQ==
            case done
                set ci_assignment =c3VjY2Vzcw==
        end
        if test "$pr_state[1]" = OPEN; and test "$pr_state[3]" = CONFLICTING
            set ci_assignment =Y29uZmxpY3Q=
        end
        printf '\e]1337;SetUserVar=remote-branch-ci-status%s\e\\' "$ci_assignment"

        if test "$ci_status[1]" = failed
            printf '\e]9;❌ PR #%s CI failed: %s\e\\' "$pr" "$title"
            echo ' ❌ CI failed or was cancelled'
            printf '   %s\n' $ci_status[2..-1]
            printf '\e]9;4;0\e\\'
            return 1
        end

        if test "$ci_status[1]" = done
            if test "$auto_merge" = true
                if test "$merge_requested" = false
                    echo ' ✅ CI finished; requesting merge'
                    if not gh pr merge "$url" --merge
                        printf '\e]9;❌ PR #%s could not be merged: %s\e\\' "$pr" "$title"
                        echo " ❌ merge failed: $url"
                        printf '\e]9;4;0\e\\'
                        return 1
                    end
                    set merge_requested true
                    continue
                end
            else
                if test "$ci_done_seen" = true
                    printf '\e]9;✅⚠️ PR #%s CI finished, but is not merged: %s\e\\' "$pr" "$title"
                    echo ' ✅⚠️ CI finished; PR is not merged'
                    printf '\e]9;4;0\e\\'
                    return
                end
                set ci_done_seen true
            end
        end

        printf '.'
        sleep 12
        printf '\e]9;4;3\e\\'
    end
end
