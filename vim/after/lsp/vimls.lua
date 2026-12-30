---@type vim.lsp.Config
return {
  ---@type lspconfig.settings.vimls
  cmd = { "vimls" },
  filetypes = { "vim" },
  root_markers = { ".git" },
  init_options = {
    runtimepath = vim.api.nvim_list_runtime_paths(),
    vimVersion = "9.0.0500",
  },
}
