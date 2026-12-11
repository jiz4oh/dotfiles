if vim.fn.has("wsl") == 1 then
  if vim.fn.executable("win32yank.exe") == 1 then
    vim.g.clipboard = {
      name = "WslClipboard",
      copy = {
        ["+"] = "win32yank.exe -i --crlf",
        ["*"] = "win32yank.exe -i --crlf",
      },
      paste = {
        ["+"] = "win32yank.exe -o --lf",
        ["*"] = "win32yank.exe -o --lf",
      },
      cache_enabled = 0,
    }

    vim.opt.clipboard = "unnamedplus"
  end
end

if vim.fn.has("nvim-0.11") == 1 then
  vim.o.winborder = "rounded"
end

local is_remote_ssh = (vim.fn.has("nvim-0.13") == 1 and vim.v.startreason == "remote-ssh")
  or vim.env.NVIM_APPNAME == "nvim-remote"

vim.F.is_ssh_session = function()
  return (vim.env.SSH_TTY ~= nil and vim.env.SSH_TTY ~= "")
    or (vim.env.SSH_CONNECTION ~= nil and vim.env.SSH_CONNECTION ~= "")
    or (vim.env.SSH_CLIENT ~= nil and vim.env.SSH_CLIENT ~= "")
    or is_remote_ssh
end

if is_remote_ssh then
  pcall(vim.cmd, "silent! detach!")
  vim.api.nvim_create_autocmd("UIEnter", {
    group = vim.api.nvim_create_augroup("remote_ssh_detachable", { clear = true }),
    callback = function()
      pcall(vim.cmd, "silent! detach!")
    end,
  })
end

vim.F.has_words_before = function()
  local unpack_fn = unpack or table.unpack
  local line, col = unpack_fn(vim.api.nvim_win_get_cursor(0))
  return col ~= 0
    and vim.api.nvim_buf_get_lines(0, line - 1, line, true)[1]:sub(col, col):match("%s") == nil
end

if vim.g.clipboard == nil then
  if vim.F.is_ssh_session() then
    vim.g.clipboard = "osc52"
  end
end
