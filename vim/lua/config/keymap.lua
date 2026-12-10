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
