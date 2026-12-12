
import React, { useState } from "react";

function Login({ onLoginSuccess, onSwitchToSignup }) {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleLogin = async (e) => {
        e.preventDefault();
        setMessage("");

        if (!email || !password) {
            setMessage("Please enter email and password.");
            return;
        }

        setLoading(true);

        try {
            const response = await fetch("http://localhost:8080/user/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    email: email,
                    password: password
                })
            });

            const data = await response.json();

            if (response.ok) {
                setMessage("Login successful!");

                if (onLoginSuccess) {
                    onLoginSuccess(data);
                }
            } else {
                setMessage(data.message || "Invalid email or password.");
            }
        } catch (error) {
            console.error("Login error:", error);
            setMessage("Unable to connect to server. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Agent Login</h2>

            <form onSubmit={handleLogin} className="space-y-3">
                <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Email</label>
                    <input
                        type="email"
                        placeholder="Enter your email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                        required
                    />
                </div>

                <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Password</label>
                    <input
                        type="password"
                        placeholder="Enter your password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                        required
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    className="w-full rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                >
                    {loading ? "Logging in..." : "Login"}
                </button>
            </form>

            {message && <p className="text-xs font-medium text-blue-700">{message}</p>}

            <p className="text-xs text-slate-500">
                Don't have an account?{" "}
                <button
                    type="button"
                    onClick={onSwitchToSignup}
                    className="font-semibold text-blue-600 hover:underline"
                >
                    Sign Up
                </button>
            </p>
        </div>
    );
}

export default Login;
