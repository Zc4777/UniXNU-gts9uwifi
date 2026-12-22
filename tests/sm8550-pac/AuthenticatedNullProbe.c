/* SPDX-License-Identifier: BSD-2-Clause */
#include <ptrauth.h>

struct thread_label_probe {
    void * __ptrauth(ptrauth_key_process_independent_data, 1,
                    ptrauth_string_discriminator("ucred.cr_label"),
                    "authenticates-null-values") label;
};

void *load_thread_label(struct thread_label_probe *cred)
{
    return cred->label;
}

void store_thread_label(struct thread_label_probe *cred, void *label)
{
    cred->label = label;
}
