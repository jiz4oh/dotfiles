local ensure_installed = {
  "fixjson",
  "harper-ls",
}

if vim.g.as_ide == 1 then
  ensure_installed = vim.list_extend(ensure_installed, {
    -- you can pin a tool to a particular version

    -- you can turn off/on auto_update per tool
    "shfmt",

    "vim-language-server",
    "vint",

    -- {{{go tools
    "gopls",
    "golangci-lint",
    "goimports",
    "golines",
    "gomodifytags",
    "gotests",
    "impl",
    "json-to-struct",
    "staticcheck",
    -- }}}

    "lua-language-server",
    "stylua",

    "typescript-language-server",
    "jq",

    "typos_lsp",

    "yaml-language-server",
    "yamllint",

    "ruff",

    "rubyfmt",
  })
end

---@type LazyPluginSpec
return {
  "WhoIsSethDaniel/mason-tool-installer.nvim",
  optional = true,
  event = { "VeryLazy" },
  cmd = {
    "MasonToolsInstall",
    "MasonToolsUpdate",
  },
  opts = {
    -- a list of all tools you want to ensure are installed upon
    -- start
    ensure_installed = ensure_installed,

    -- if set to true this will check each tool for updates. If updates
    -- are available the tool will be updated. This setting does not
    -- affect :MasonToolsUpdate or :MasonToolsInstall.
    -- Default: false
    auto_update = false,

    -- automatically install / update on startup. If set to false nothing
    -- will happen on startup. You can use :MasonToolsInstall or
    -- :MasonToolsUpdate to install tools and check for updates.
    -- Default: true
    run_on_start = not (vim.fn.has("nvim-0.13") == 1 and vim.v.startreason == "remote-ssh"),

    -- set a delay (in ms) before the installation starts. This is only
    -- effective if run_on_start is set to true.
    -- e.g.: 5000 = 5 second delay, 10000 = 10 second delay, etc...
    -- Default: 0
    start_delay = 3000, -- 3 second delay

    -- Only attempt to install if 'debounce_hours' number of hours has
    -- elapsed since the last time Neovim was started. This stores a
    -- timestamp in a file named stdpath('data')/mason-tool-installer-debounce.
    -- This is only relevant when you are using 'run_on_start'. It has no
    -- effect when running manually via ':MasonToolsInstall' etc....
    -- Default: nil
    debounce_hours = 5, -- at least 5 hours between attempts to install/update

    -- By default all integrations are enabled. If you turn on an integration
    -- and you have the required module(s) installed this means you can use
    -- alternative names, supplied by the modules, for the thing that you want
    -- to install. If you turn off the integration (by setting it to false) you
    -- cannot use these alternative names. It also suppresses loading of those
    -- module(s) (assuming any are installed) which is sometimes wanted when
    -- doing lazy loading.
    integrations = {
      ["mason-lspconfig"] = true,
      ["mason-null-ls"] = true,
      ["mason-nvim-dap"] = true,
    },
  },
  dependencies = {
    "williamboman/mason.nvim",
  },
}
