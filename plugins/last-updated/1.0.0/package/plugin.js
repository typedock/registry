function boot(ctx) {
  function date(renderCtx) {
    var post = renderCtx && renderCtx.post;
    var value = post && post.updated_at;
    return typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value)
      ? value.slice(0, 10) : "";
  }

  ctx.registerComponent("last_updated", "Last Updated", function (params, renderCtx) {
    var day = date(renderCtx);
    if (!day) return "";
    var label = String((params && params.label) || "Last updated");
    return '<p class="td-last-updated">' + ctx.escapeHtml(label) +
      ': <time datetime="' + day + '">' + day + '</time></p>';
  }, {
    placeable: ["block", "slot"],
    params: [{name: "label", label: "Label", type: "text", default: "Last updated"}],
    markdown: function (params, renderCtx) {
      var day = date(renderCtx);
      return day ? "_Last updated: " + day + "_" : "";
    }
  });
}
