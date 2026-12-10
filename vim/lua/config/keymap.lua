vim.keymap.set("n", "<leader>R", function()
  vim.notify("Neovim restarting!", vim.log.levels.INFO)
  vim.cmd("restart")
end, { desc = "Restart Neovim (restore session)" })

vim.keymap.set("n", "<C-r>", "<cmd>Undotree<cr>", { desc = "Toggle built-in Undotree" })

vim.keymap.set("n", "gof", function()
  vim.ui.open(vim.fn.expand("%:p"))
end)

vim.keymap.set("n", "goF", function()
  vim.ui.open(vim.fn.getcwd())
end)

vim.keymap.set("n", "<leader>=", "q=", { desc = "Multicursor: toggle follow mode" })
vim.keymap.set("n", "<leader>q", "q", { desc = "Record macro" })

if vim.fn.has("nvim-0.13") == 1 then
  local mc_ns = vim.api.nvim_create_namespace("nvim.multicursor")

  local function ensure_mc_mark(row0, col0)
    local existing = vim.api.nvim_buf_get_extmarks(0, mc_ns, { row0, col0 }, { row0, col0 }, { limit = 1 })
    if #existing == 0 then
      vim.api.nvim_buf_set_extmark(0, mc_ns, row0, col0, {})
    end
  end

  local function add_cursor_vert(dir)
    if vim.v.cascading then
      return
    end
    local count = vim.v.count1
    local last_line = vim.api.nvim_buf_line_count(0)
    local motion = dir > 0 and "j" or "k"
    local was_follow = vim.bo.follow
    local moved = false
    vim.bo.follow = false

    local ok, err = pcall(function()
      for _ = 1, count do
        local pos = vim.api.nvim_win_get_cursor(0)
        local target = pos[1] + dir
        if target < 1 or target > last_line then
          break
        end
        ensure_mc_mark(pos[1] - 1, pos[2])
        vim.cmd("normal! " .. motion)
        local new_pos = vim.api.nvim_win_get_cursor(0)
        ensure_mc_mark(new_pos[1] - 1, new_pos[2])
        moved = true
      end
    end)

    vim.bo.follow = moved and true or was_follow
    if not ok then
      error(err)
    end
  end

  vim.keymap.set("n", "<C-n>", function()
    add_cursor_vert(1)
  end, { desc = "Multicursor: add cursor down" })

  vim.keymap.set("n", "<C-p>", function()
    add_cursor_vert(-1)
  end, { desc = "Multicursor: add cursor up" })

  vim.keymap.set({ "n", "x" }, "<M-n>", "]C", { desc = "Multicursor: next cursor" })
  vim.keymap.set({ "n", "x" }, "<M-p>", "[C", { desc = "Multicursor: prev cursor" })
end
