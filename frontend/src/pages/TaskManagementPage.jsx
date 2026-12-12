import React, { useCallback, useEffect, useState } from "react";
import Login from "../component/Login";
import Signup from "../component/Signup";
import {
  completeTask,
  createTaskForUser,
  createTaskUser,
  deleteTask,
  getTasks,
  getUsers,
} from "../services/api";

function TaskManagementPage({ loggedInUser, onLoginSuccess, onLogout }) {
  const [authView, setAuthView] = useState("login");
  const [users, setUsers] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [newUserName, setNewUserName] = useState("");
  const [newUserEmail, setNewUserEmail] = useState("");
  const [selectedUserId, setSelectedUserId] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDescription, setTaskDescription] = useState("");
  const [statusMessage, setStatusMessage] = useState("");

  const loadData = useCallback(async () => {
    try {
      const [usersData, tasksData] = await Promise.all([
        getUsers(),
        getTasks(),
      ]);
      setUsers(usersData || []);
      setTasks(tasksData || []);
      if ((usersData || []).length > 0 && !selectedUserId) {
        setSelectedUserId(String(usersData[0].id));
      }
    } catch (err) {
      setStatusMessage(
        "Unable to load Spring Boot tasks/users. Check MySQL connection on port 3306."
      );
    }
  }, [selectedUserId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!newUserName.trim() || !newUserEmail.trim()) return;
    try {
      const created = await createTaskUser({
        name: newUserName.trim(),
        email: newUserEmail.trim(),
      });
      setNewUserName("");
      setNewUserEmail("");
      setStatusMessage(`Created assignee '${created.name}'.`);
      await loadData();
    } catch (err) {
      setStatusMessage("Failed to create task user.");
    }
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    if (!selectedUserId || !taskTitle.trim()) return;
    try {
      await createTaskForUser(selectedUserId, {
        title: taskTitle.trim(),
        description: taskDescription.trim(),
      });
      setTaskTitle("");
      setTaskDescription("");
      setStatusMessage("Support follow-up task created.");
      await loadData();
    } catch (err) {
      setStatusMessage("Failed to create task.");
    }
  };

  const handleComplete = async (taskId) => {
    try {
      await completeTask(taskId);
      await loadData();
    } catch (err) {
      setStatusMessage("Failed to complete task.");
    }
  };

  const handleDelete = async (taskId) => {
    try {
      await deleteTask(taskId);
      await loadData();
    } catch (err) {
      setStatusMessage("Failed to delete task.");
    }
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-4">
        {loggedInUser ? (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">
              Signed In Agent
            </h2>
            <div className="rounded-xl bg-slate-50 p-4 text-sm text-slate-700 border border-slate-200">
              <p className="font-semibold text-slate-900">
                {loggedInUser.username}
              </p>
              <p className="text-xs text-slate-500">{loggedInUser.email}</p>
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Sign Out
            </button>
          </div>
        ) : authView === "login" ? (
          <Login
            onLoginSuccess={onLoginSuccess}
            onSwitchToSignup={() => setAuthView("signup")}
          />
        ) : (
          <Signup
            onSignupSuccess={() => setAuthView("login")}
            onSwitchToLogin={() => setAuthView("login")}
          />
        )}
      </div>

      <div className="space-y-6 lg:col-span-8">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900">
            Support Follow-up Task Management (Spring Boot + MySQL)
          </h2>
          {statusMessage && (
            <div className="mt-3 rounded-lg bg-blue-50 px-3 py-2 text-xs text-blue-700">
              {statusMessage}
            </div>
          )}

          <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
            <form
              onSubmit={handleCreateUser}
              className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50 p-4"
            >
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-600">
                Add Task Assignee
              </h3>
              <input
                type="text"
                placeholder="Agent Name"
                value={newUserName}
                onChange={(e) => setNewUserName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              />
              <input
                type="email"
                placeholder="Agent Email"
                value={newUserEmail}
                onChange={(e) => setNewUserEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-900"
              >
                Create Assignee
              </button>
            </form>

            <form
              onSubmit={handleCreateTask}
              className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50 p-4"
            >
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-600">
                Assign Support Task
              </h3>
              <select
                value={selectedUserId}
                onChange={(e) => setSelectedUserId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              >
                <option value="">Select Assignee</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name} ({u.email})
                  </option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Task Title"
                value={taskTitle}
                onChange={(e) => setTaskTitle(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              />
              <input
                type="text"
                placeholder="Task Description"
                value={taskDescription}
                onChange={(e) => setTaskDescription(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                Add Task
              </button>
            </form>
          </div>

          <div className="mt-5 space-y-2">
            {tasks.length === 0 ? (
              <p className="text-sm text-slate-500">No tasks created yet.</p>
            ) : (
              tasks.map((task) => (
                <div
                  key={task.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5"
                >
                  <div>
                    <p className="font-semibold text-slate-900">{task.title}</p>
                    {task.description && (
                      <p className="text-xs text-slate-500">
                        {task.description}
                      </p>
                    )}
                    <span
                      className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        task.status === "COMPLETED"
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {task.status}
                    </span>
                  </div>
                  <div className="flex gap-2">
                    {task.status !== "COMPLETED" && (
                      <button
                        type="button"
                        onClick={() => handleComplete(task.id)}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Complete
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleDelete(task.id)}
                      className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default TaskManagementPage;
