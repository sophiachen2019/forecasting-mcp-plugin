# Forecasting private pilot

Use the forecasting plugin to explore synthetic time series, compare candidate models and review saved forecasts. Anyone can install this public plugin. [Request private MCP access](https://www.scurvedata.com/forecasting-agent/#pilot) with the Google account you’ll use to sign in. Wait for approval before connecting. Use synthetic test data only.

## Claude Code

```text
/plugin marketplace add sophiachen2019/forecasting-mcp-plugin
/plugin install forecasting@s-curve-forecasting
/reload-plugins
```

Run `/mcp`, select **forecasting**, choose **Authenticate**, then sign in with your invited Google account.

## Codex

Already installed from the public repository? Run `codex plugin marketplace upgrade s-curve-forecasting` and then `codex plugin add forecasting@s-curve-forecasting`.

If Codex says this marketplace already uses a different source, check your configured source first. Only if it is the old private `sophiachen2019/forecasting-plugin` marketplace, run `codex plugin marketplace remove s-curve-forecasting` before the commands below. This leaves the separate MCP connection in place.

For a new installation or migration, run

```sh
codex plugin marketplace add https://github.com/sophiachen2019/forecasting-mcp-plugin.git
codex plugin add forecasting@s-curve-forecasting
```

Register the hosted service once. If `codex mcp get forecasting` already shows the URL below, keep your existing configuration. For a new connection, run

```sh
codex mcp add forecasting --url https://forecasting-mcp-oauth-154742125932.us-central1.run.app/mcp/
```

Complete Google sign-in if prompted. Check the connection with `codex mcp list`. If the server is listed but needs authorization, run `codex mcp login forecasting`. For slow runs, the [optional server settings](plugins/forecasting/clients/private-pilot/codex.toml) include longer timeouts. Keep only one entry for this server.

Open a fresh chat and ask “Check my forecasting connection, list the demos and verify that CSV preview is available. Do not upload anything.”

- Missing server? Check `codex mcp get forecasting` before adding it.
- OAuth discovery error or HTTP 500? Wait a moment and retry `codex mcp login forecasting` once. An invitation error means you should check the approved Google email.
- Signed in but CSV preview is missing? Refresh the MCP connection and open a new chat. Verify `preview_csv_import` is listed before reinstalling.

## Your first forecast

Ask “Which account am I connected as? Walk me through my first forecast.” The plugin checks your workspace and lists its synthetic metrics. Pick one and a horizon. Review the metric, segment, data cutoff, frequency, holdout and model choice, then confirm the run. The result includes point estimates, uncertainty and how the model performed on past observations. You can then ask for a saved baseline or compare models.

## Can I test my own CSV?

Yes. Use synthetic test data only. Attach a CSV or give your client a readable file path and ask “Preview my synthetic CSV. Use week as the date, signups as the metric and channel as a dimension.”

1. Check the preview for the expected dates, metrics, segments, row counts and warnings. The pilot stages a copy for up to 15 minutes.
2. Correct any mapping issues and preview again. Confirm only when you are ready to replace all active metrics in your private pilot workspace. Saved snapshots remain available.
3. The plugin verifies the imported version and series. Ask for a forecast on the new metric. Web portal uploads live in a separate workspace.

Use ISO dates such as `2026-01-05`. Long files can use `date,metric_id,value,segment_id`. Wide files can use `week,signups,trials,channel`. Missing or nonnumeric metric values and duplicate dates within one series must be resolved before importing. The pilot accepts up to 512 KiB, 10,000 data rows, 32 columns, 32 metrics and 250 metric/segment series per CSV.

## Send feedback

Say “Send feedback” and describe the issue or idea. The plugin previews the exact message and category for the Forecasting Agent team. Confirm to send, edit the draft, or cancel.
